
import { publishToMeta } from "./meta-publisher";

async function main() {
  const pageId = process.env.META_PAGE_ID;
  const instagramId = process.env.META_INSTAGRAM_ID;
  const pageToken = process.env.META_PAGE_ACCESS_TOKEN;
  const imageUrl = process.env.META_IMAGE_URL;
  const caption = process.env.META_CAPTION;

  if (!pageId || !instagramId || !pageToken || !imageUrl || !caption) {
    throw new Error("Missing Meta publishing environment variables");
  }

  const result = await publishToMeta({
    pageId,
    instagramId,
    pageToken,
    imageUrl,
    caption,
  });

  console.log("Facebook and Instagram published successfully", result);
}

main().catch((error) => {
  console.error("Meta publishing failed:", error);
  process.exitCode = 1;
});

