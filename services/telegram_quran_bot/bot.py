from __future__ import annotations
import argparse, asyncio, json, logging, os, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime, time, timedelta
from pathlib import Path
from services.telegram_quran_bot.config import Schedule, Settings, load_settings
from services.telegram_quran_bot.content import CONTENT_PATH, choose_content, format_message, load_content
from services.telegram_quran_bot.deduplication import claim_post, get_claimed_content_index, has_claim

LOGGER = logging.getLogger("telegram_quran_bot")

def next_occurrence(now: datetime, at: time) -> datetime:
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware.")
    candidate = now.replace(hour=at.hour, minute=at.minute, second=0, microsecond=0)
    if candidate <= now:
        candidate += timedelta(days=1)
    return candidate

def send_telegram_message(settings: Settings, message: str) -> None:
    endpoint = f"https://api.telegram.org/bot{settings.bot_token}/sendMessage"
    payload = json.dumps({"chat_id":settings.channel_id,"text":message,"disable_web_page_preview":True}).encode("utf-8")
    request = urllib.request.Request(endpoint,data=payload,headers={"Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(request,timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Telegram API returned HTTP {exc.code}.") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach Telegram (network error: {type(exc.reason).__name__}).") from None
    except (TimeoutError,json.JSONDecodeError,UnicodeDecodeError):
        raise RuntimeError("Telegram returned a response that could not be read.") from None
    if not result.get("ok"):
        raise RuntimeError(f"Telegram rejected the message (error code {result.get('error_code','unknown')}).")

def telegram_api_get(settings: Settings, method: str, parameters: dict[str,str] | None = None) -> dict:
    query = urllib.parse.urlencode(parameters or {})
    endpoint = f"https://api.telegram.org/bot{settings.bot_token}/{method}"
    if query: endpoint += "?" + query
    request = urllib.request.Request(endpoint,headers={"Accept":"application/json"},method="GET")
    try:
        with urllib.request.urlopen(request,timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Telegram API returned HTTP {exc.code} during {method}.") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach Telegram (network error: {type(exc.reason).__name__}).") from None
    except (TimeoutError,json.JSONDecodeError,UnicodeDecodeError):
        raise RuntimeError(f"Telegram returned an unreadable response during {method}.") from None
    if not isinstance(payload,dict) or not payload.get("ok"):
        code = payload.get("error_code","unknown") if isinstance(payload,dict) else "unknown"
        raise RuntimeError(f"Telegram rejected {method} (error code {code}).")
    result = payload.get("result")
    if not isinstance(result,dict): raise RuntimeError(f"Telegram returned an unexpected result during {method}.")
    return result

def verify_telegram_connection(settings: Settings) -> None:
    bot = telegram_api_get(settings,"getMe")
    bot_id = bot.get("id")
    if not isinstance(bot_id,int): raise RuntimeError("Telegram did not return a valid bot identity.")
    chat = telegram_api_get(settings,"getChat",{"chat_id":settings.channel_id})
    if chat.get("type") != "channel": raise RuntimeError("TELEGRAM_CHANNEL_ID does not point to a Telegram channel.")
    member = telegram_api_get(settings,"getChatMember",{"chat_id":settings.channel_id,"user_id":str(bot_id)})
    status = member.get("status")
    if not (status == "creator" or (status == "administrator" and member.get("can_post_messages") is True)):
        raise RuntimeError("The bot lacks channel posting permission; add it as an administrator with permission to post.")

async def publish_category(settings: Settings, category: str, content_index: int) -> None:
    library = load_content(CONTENT_PATH)
    items = library.get(category,())
    if not items: raise ValueError(f"No content is configured for category: {category}.")
    if content_index < 0 or content_index >= len(items): raise ValueError("Content index is outside the current library.")
    await asyncio.to_thread(send_telegram_message,settings,format_message(items[content_index]))
    LOGGER.info("Published text post %s, item %d.",category,content_index+1)

async def post_for_schedule(settings: Settings, schedule: Schedule, day_index: int) -> None:
    item = choose_content(load_content(CONTENT_PATH),schedule.category,day_index)
    await asyncio.to_thread(send_telegram_message,settings,format_message(item))
    LOGGER.info("Published %s.",schedule.category)

async def schedule_loop(settings: Settings, schedule: Schedule) -> None:
    while True:
        now = datetime.now(settings.timezone)
        next_post = next_occurrence(now,schedule.at)
        await asyncio.sleep(max((next_post-now).total_seconds(),0))
        try:
            await post_for_schedule(settings,schedule,datetime.now(settings.timezone).date().toordinal())
        except Exception as exc:
            LOGGER.error("Could not publish %s: %s",schedule.category,exc)

def print_preview(categories: list[str] | None = None) -> None:
    library = load_content(CONTENT_PATH)
    for category in (categories or list(library)):
        print(format_message(choose_content(library,category,date.today().toordinal())))
        print()

async def run_bot() -> None:
    settings = load_settings()
    library = load_content(CONTENT_PATH)
    unknown = sorted({s.category for s in settings.schedules}-library.keys())
    if unknown: raise ValueError(f"Scheduled slots have no content: {', '.join(unknown)}.")
    LOGGER.info("Text-only scheduler started in %s with %d daily posts.",settings.timezone_name,len(settings.schedules))
    LOGGER.info("No message is sent at startup; first post waits for its scheduled time.")
    await asyncio.gather(*(schedule_loop(settings,s) for s in settings.schedules))

def main() -> None:
    parser = argparse.ArgumentParser(description="Text-only Quran and adhkar Telegram scheduler.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview",nargs="*",metavar="CATEGORY")
    mode.add_argument("--check-connection",action="store_true")
    mode.add_argument("--claim-once",metavar="CATEGORY")
    mode.add_argument("--send-claimed",metavar="CATEGORY")
    parser.add_argument("--state-file",type=Path)
    parser.add_argument("--post-date")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
    if args.preview is not None:
        try: print_preview(args.preview or None)
        except ValueError as exc: parser.error(str(exc))
        return
    if args.check_connection:
        try: verify_telegram_connection(load_settings())
        except (ValueError,RuntimeError) as exc: parser.exit(1,f"Connection check failed: {exc}\\n")
        print("Telegram connection and channel posting permission verified. No message was sent.")
        return
    if args.claim_once is not None:
        if args.state_file is None: parser.error("--claim-once requires --state-file.")
        try:
            library=load_content(CONTENT_PATH)
            if args.claim_once not in library: raise ValueError(f"No content for slot: {args.claim_once}.")
            should_send,post_date=claim_post(args.state_file,args.claim_once,content_count=len(library[args.claim_once]),timezone_name=os.environ.get("TIMEZONE","Africa/Algiers"))
        except ValueError as exc: parser.exit(1,f"Could not claim post: {exc}\\n")
        print(f"should_send={'true' if should_send else 'false'}")
        print(f"post_date={post_date.isoformat()}")
        if should_send: print(f"content_index={get_claimed_content_index(args.state_file,args.claim_once,post_date)}")
        return
    if args.send_claimed is not None:
        if args.state_file is None or args.post_date is None: parser.error("--send-claimed requires --state-file and --post-date.")
        try:
            post_date=date.fromisoformat(args.post_date)
            if not has_claim(args.state_file,args.send_claimed,post_date): raise ValueError("No matching post claim exists.")
            settings=load_settings()
            index=get_claimed_content_index(args.state_file,args.send_claimed,post_date)
            asyncio.run(publish_category(settings,args.send_claimed,index))
        except (ValueError,RuntimeError) as exc: parser.exit(1,f"Could not publish claimed post: {exc}\\n")
        return
    try: asyncio.run(run_bot())
    except KeyboardInterrupt: LOGGER.info("Scheduler stopped.")
    except ValueError as exc: parser.error(str(exc))

if __name__ == "__main__":
    main()
