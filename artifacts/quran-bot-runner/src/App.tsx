import { type ReactNode } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Activity, ArrowDownLeft, BookOpen, Check, Clock3, Command, Compass, LockKeyhole, Moon, Play, Sun, Terminal, Wifi } from 'lucide-react';
import { ErrorBoundary } from '@/components/error-boundary';
import { Toaster } from '@/components/ui/toaster';
import { TooltipProvider } from '@/components/ui/tooltip';
import NotFound from '@/pages/not-found';
import { Route, Switch, useLocation, Router as WouterRouter } from 'wouter';

type ScheduleItem = { category: string; time: string; timezone: string; label: string; period: 'morning' | 'day' | 'evening' };
type CommandGuide = { label: string; command: string; purpose: string; icon: typeof Activity; tone: 'preview' | 'check' | 'start' };

const schedule: ScheduleItem[] = [
  { category: 'أذكار الصباح', time: '07:00', timezone: 'Africa/Algiers · UTC+01', label: 'بداية اليوم', period: 'morning' },
  { category: 'آية من القرآن', time: '09:00', timezone: 'Africa/Algiers · UTC+01', label: 'ورد قرآني', period: 'day' },
  { category: 'دعاء', time: '13:00', timezone: 'Africa/Algiers · UTC+01', label: 'منتصف النهار', period: 'day' },
  { category: 'أذكار المساء', time: '18:00', timezone: 'Africa/Algiers · UTC+01', label: 'سكينة المساء', period: 'evening' },
  { category: 'تذكير', time: '20:00', timezone: 'Africa/Algiers · UTC+01', label: 'ختام اليوم', period: 'evening' },
];

const commands: CommandGuide[] = [
  { label: 'معاينة الجدول', command: 'python -m services.telegram_quran_bot.bot --preview', purpose: 'اعرض الرسائل ومواعيدها محلياً دون إرسالها إلى القناة.', icon: Activity, tone: 'preview' },
  { label: 'فحص الاتصال', command: 'python -m services.telegram_quran_bot.bot --check-connection', purpose: 'تحقق للقراءة فقط من إعداد الاتصال والوصول إلى القناة.', icon: Wifi, tone: 'check' },
  { label: 'تشغيل البوت', command: 'python -m services.telegram_quran_bot.bot', purpose: 'ابدأ خدمة الجدولة بعد التأكد من الإعدادات والفحص.', icon: Play, tone: 'start' },
];

const queryClient = new QueryClient();

function Home() {
  return (
    <main dir="rtl" lang="ar" className="page-shell min-h-[100dvh] text-[#203b32]">
      <div className="mx-auto max-w-[1280px] px-5 pb-14 pt-5 sm:px-8 lg:px-12">
        <header className="fade-up flex items-center justify-between border-b border-[#d9d4c4] pb-4">
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-[13px] bg-[#244b3e] text-[#f3e7bf]">
              <BookOpen size={19} strokeWidth={1.7} />
            </div>
            <div>
              <div className="arabic text-[17px] font-bold leading-5">رفيق القناة</div>
              <div className="mt-1 text-[10px] font-semibold tracking-[.16em] text-[#738178]">QURAN BOT · OPERATIONS</div>
            </div>
          </div>
          <div className="flex items-center gap-2 rounded-full border border-[#d8d5c9] bg-[#f8f6ef]/80 px-3 py-2 text-xs text-[#54665c]">
            <span className="h-2 w-2 rounded-full bg-[#839c75]" />
            <span className="arabic">مرجع التشغيل</span>
          </div>
        </header>

        <section className="fade-up delay-1 relative mt-8 overflow-hidden rounded-[28px] bg-[#21483b] px-6 py-8 text-[#f4f0df] sm:px-10 sm:py-11 lg:px-14">
          <div className="pointer-events-none absolute -left-16 -top-20 h-72 w-72 rounded-full border border-[#cdbb83]/15" />
          <div className="pointer-events-none absolute -left-5 -top-9 h-52 w-52 rounded-full border border-[#cdbb83]/20" />
          <div className="relative z-10 grid gap-8 lg:grid-cols-[1fr_280px] lg:items-end">
            <div>
              <div className="mb-4 flex items-center gap-2 text-[11px] font-semibold tracking-[.13em] text-[#d8c995]">
                <Compass size={14} />
                <span>دليل النشر والتشغيل</span>
                <span className="h-px w-8 bg-[#d8c995]/50" />
                <span className="mono text-[10px] tracking-normal">ALGERIA · UTC+01</span>
              </div>
              <h1 className="arabic max-w-[740px] text-[35px] font-semibold leading-[1.35] sm:text-[46px]">
                للذكر موعدٌ، <span className="text-[#d9c88f]">وللتشغيل خطوات واضحة.</span>
              </h1>
              <p className="arabic mt-4 max-w-[620px] text-[16px] leading-8 text-[#e1e6db]/80">
                مرجع هادئ لمواعيد البوت وإعداده الآمن. راجع الجدول، افحص الاتصال، ثم شغّل الخدمة من بيئتك.
              </p>
            </div>
            <div className="rounded-2xl border border-white/10 bg-[#16392f]/50 p-5">
              <div className="flex items-center justify-between text-[#d9c88f]">
                <span className="arabic text-sm">إيقاع اليوم</span><Clock3 size={16} />
              </div>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="mono text-4xl font-medium tracking-[-.07em]">05</span>
                <span className="arabic text-sm text-[#e1e6db]/70">مواعيد مجدولة</span>
              </div>
              <div className="mt-4 h-px bg-white/10" />
              <div className="arabic mt-3 flex justify-between text-xs text-[#e1e6db]/65">
                <span>أول رسالة</span><span dir="ltr" className="mono text-[#f4f0df]">07:00</span>
                <span>آخر رسالة</span><span dir="ltr" className="mono text-[#f4f0df]">20:00</span>
              </div>
            </div>
          </div>
          <div className="arabic relative z-10 mt-8 flex flex-wrap items-center gap-x-3 gap-y-2 border-t border-white/10 pt-4 text-xs text-[#dfe5da]/70">
            <span className="inline-flex items-center gap-1.5"><LockKeyhole size={13} /> لا تُعرض قيم الأسرار هنا</span>
            <span className="text-white/25">/</span>
            <span>المعاينة والفحص لا يرسلان رسائل</span>
          </div>
        </section>

        <section className="fade-up delay-2 mt-11" aria-labelledby="schedule-heading">
          <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
            <div>
              <div className="arabic text-xs font-semibold text-[#a2864d]">01 / جدول النشر</div>
              <h2 id="schedule-heading" className="arabic mt-1 text-[26px] font-semibold tracking-[-.02em]">مواعيد اليوم</h2>
            </div>
            <div className="arabic inline-flex items-center gap-2 rounded-full border border-[#d9d4c4] bg-[#f8f6ef] px-3 py-2 text-xs text-[#637269]">
              <Clock3 size={14} className="text-[#8a7448]" /> توقيت الجزائر · UTC+01
            </div>
          </div>
          <div className="overflow-hidden rounded-[22px] border border-[#ddd8c9] bg-[#fbf9f2]/90">
            <div className="hidden grid-cols-[1fr_190px_180px] border-b border-[#e6e1d4] bg-[#f1eee3] px-6 py-3 text-[11px] font-semibold text-[#7e897f] sm:grid">
              <span className="arabic">المحتوى</span><span className="arabic">التوقيت المحلي</span><span className="arabic">الفترة</span>
            </div>
            <div className="divide-y divide-[#e9e5d9]">
              {schedule.map((item, index) => (
                <div key={item.time} data-testid={`schedule-item-${item.time}`} className="group grid grid-cols-[1fr_auto] items-center gap-x-4 px-5 py-4 transition-colors hover:bg-[#f5f2e8] sm:grid-cols-[1fr_190px_180px] sm:px-6">
                  <div className="flex min-w-0 items-center gap-3">
                    <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl ${item.period === 'morning' ? 'bg-[#e8eadc] text-[#58715a]' : item.period === 'evening' ? 'bg-[#eee7d6] text-[#9a7945]' : 'bg-[#e4ece8] text-[#487465]'}`}>
                      {item.period === 'morning' ? <Sun size={17} strokeWidth={1.7} /> : item.period === 'evening' ? <Moon size={17} strokeWidth={1.7} /> : <BookOpen size={16} strokeWidth={1.7} />}
                    </span>
                    <div className="min-w-0">
                      <div className="arabic truncate text-[16px] font-semibold">{item.category}</div>
                      <div className="arabic mt-0.5 text-[11px] text-[#899187] sm:hidden">{item.timezone}</div>
                    </div>
                  </div>
                  <div className="text-left" dir="ltr">
                    <div className="mono text-[17px] font-medium tracking-[-.04em] text-[#284b3e]">{item.time}</div>
                    <div className="mono mt-0.5 text-[9px] text-[#899187]">{item.timezone}</div>
                  </div>
                  <div className="hidden items-center gap-2 sm:flex">
                    <span className="h-1.5 w-1.5 rounded-full bg-[#b29a61]" />
                    <span className="arabic text-xs text-[#68776d]">{item.label}</span>
                  </div>
                </div>
              ))}
            </div>
            <div className="flex items-center gap-2 border-t border-[#e6e1d4] px-5 py-3 text-[11px] text-[#7f897f] sm:px-6">
              <Check size={13} className="text-[#728970]" />
              <span className="arabic">التوقيت ثابت على منطقة الجزائر الزمنية، لا على توقيت جهازك.</span>
            </div>
          </div>
        </section>

        <section className="fade-up delay-3 mt-12 grid gap-8 lg:grid-cols-[1.1fr_.9fr]">
          <div>
            <div className="mb-5">
              <div className="arabic text-xs font-semibold text-[#a2864d]">02 / إجراءات آمنة</div>
              <h2 className="arabic mt-1 text-[26px] font-semibold">من المعاينة إلى التشغيل</h2>
              <p className="arabic mt-2 text-sm leading-7 text-[#778279]">نفّذ الأوامر من مجلد المشروع، وبالترتيب الذي يناسب حاجتك.</p>
            </div>
            <div className="space-y-3">
              {commands.map((item, index) => {
                const Icon = item.icon;
                return (
                  <article key={item.command} data-testid={`command-guide-${item.tone}`} className="rounded-[18px] border border-[#ddd8c9] bg-[#fbf9f2]/90 p-4 sm:p-5">
                    <div className="flex items-start gap-4">
                      <span className="mono mt-0.5 text-[11px] text-[#a18c5e]">0{index + 1}</span>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-2">
                          <h3 className="arabic text-[16px] font-semibold">{item.label}</h3>
                          <Icon size={16} className={item.tone === 'start' ? 'text-[#9b7942]' : 'text-[#668172]'} />
                        </div>
                        <p className="arabic mt-1 text-[13px] leading-6 text-[#778279]">{item.purpose}</p>
                        <div className="mono mt-3 flex items-center gap-2 overflow-x-auto rounded-xl bg-[#eae9df] px-3 py-2.5 text-[11px] text-[#315446]" dir="ltr">
                          <Terminal size={13} className="shrink-0 text-[#8f805a]" />
                          <code className="whitespace-nowrap">{item.command}</code>
                        </div>
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          </div>

          <div>
            <div className="mb-5">
              <div className="arabic text-xs font-semibold text-[#a2864d]">03 / إعداد البيئة</div>
              <h2 className="arabic mt-1 text-[26px] font-semibold">مفاتيح الإعداد</h2>
              <p className="arabic mt-2 text-sm leading-7 text-[#778279]">أضف القيم في بيئة التشغيل فقط. هذا المرجع يعرض أسماء المتغيرات دون قيمها.</p>
            </div>
            <div className="overflow-hidden rounded-[22px] bg-[#e9e7dc]">
              <div className="flex items-center justify-between border-b border-[#d7d5c9] px-5 py-4">
                <div className="flex items-center gap-2">
                  <LockKeyhole size={15} className="text-[#617b6b]" />
                  <span className="arabic text-sm font-semibold">أسماء المتغيرات</span>
                </div>
                <span className="arabic rounded-full bg-[#f4f1e7] px-2.5 py-1 text-[10px] text-[#7b867d]">قيم مخفية</span>
              </div>
              <div className="space-y-2 p-4">
                {['TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHANNEL_ID'].map((name, index) => (
                  <div key={name} data-testid={`secret-variable-${index + 1}`} className="flex items-center justify-between gap-3 rounded-xl border border-[#d8d7cc] bg-[#f8f6ee] px-4 py-3">
                    <code className="mono text-[12px] font-medium text-[#315446]" dir="ltr">{name}</code>
                    <LockKeyhole size={13} className="shrink-0 text-[#a29679]" />
                  </div>
                ))}
              </div>
              <div className="mx-4 mb-4 rounded-xl border border-[#d4d4c8] bg-[#f2f0e6] p-4">
                <div className="flex items-start gap-3">
                  <LockKeyhole size={15} className="mt-1 shrink-0 text-[#8c7549]" />
                  <p className="arabic text-[12px] leading-6 text-[#69776d]">لا تضع الأسرار في الشيفرة أو سجلات الأوامر، ولا تشارك ملف البيئة. حدّث الرمز فوراً إذا انكشف.</p>
                </div>
              </div>
            </div>
            <div className="mt-4 rounded-[18px] border border-[#d9d4c4] bg-[#f8f6ef]/80 p-4">
              <div className="flex items-center gap-2 text-[#4d6b5d]">
                <ArrowDownLeft size={15} />
                <span className="arabic text-sm font-semibold">قبل البدء</span>
              </div>
              <p className="arabic mt-2 text-[12px] leading-6 text-[#778279]">تأكد من ضبط المنطقة الزمنية، وصحة صلاحيات البوت في القناة، ثم راجع المعاينة قبل تشغيل الخدمة.</p>
            </div>
          </div>
        </section>

        <footer className="mt-12 flex flex-col gap-3 border-t border-[#d9d4c4] pt-5 text-[11px] text-[#899187] sm:flex-row sm:items-center sm:justify-between">
          <div className="arabic">مرجع تشغيلي ثابت · لا يتحكم هذا الموقع في البوت ولا يرسل رسائل.</div>
          <div className="flex items-center gap-2"><Command size={13} /><span className="mono">QURAN BOT / OPS</span></div>
        </footer>
      </div>
    </main>
  );
}

function Router() {
  return (
    <RoutedErrorBoundary>
      <Switch>
        <Route path="/" component={Home} />
        <Route component={NotFound} />
      </Switch>
    </RoutedErrorBoundary>
  );
}

function RoutedErrorBoundary({ children }: { children: ReactNode }) {
  const [location] = useLocation();
  return <ErrorBoundary resetKey={location}>{children}</ErrorBoundary>;
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <WouterRouter base={import.meta.env.BASE_URL.replace(/\/$/, '')}>
          <Router />
        </WouterRouter>
        <Toaster />
      </TooltipProvider>
    </QueryClientProvider>
  );
}

export default App;
