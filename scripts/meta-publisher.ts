
const GRAPH_API = "https://graph.facebook.com/v23.0";

type PublishConfig = {
  pageId: string;
  instagramId: string;
  pageToken: string;
  imageUrl: string;
  caption: string;
};

export async function publishToMeta(config: PublishConfig) {
  const { pageId, instagramId, pageToken, imageUrl, caption } = config;

  // نشر الصورة على Facebook
  const facebook = await fetch(
    `${GRAPH_API}/${pageId}/photos`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        url: imageUrl,
        caption,
        access_token: pageToken,
      }),
    }
  );

  const facebookResult = await facebook.json();
  if (!facebook.ok) {
    throw new Error(`Facebook: ${JSON.stringify(facebookResult)}`);
  }

  // إنشاء حاوية Instagram
  const container = await fetch(
    `${GRAPH_API}/${instagramId}/media`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        image_url: imageUrl,
        caption,
        access_token: pageToken,
      }),
    }
  );

  const containerResult = await container.json();
  if (!container.ok || !containerResult.id) {
    throw new Error(`Instagram container: ${JSON.stringify(containerResult)}`);
  }

  // نشر Instagram
  const instagram = await fetch(
    `${GRAPH_API}/${instagramId}/media_publish`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        creation_id: containerResult.id,
        access_token: pageToken,
      }),
    }
  );

  const instagramResult = await instagram.json();
  if (!instagram.ok) {
    throw new Error(`Instagram: ${JSON.stringify(instagramResult)}`);
  }

  return {
    facebook: facebookResult,
    instagram: instagramResult,
  };
    }
