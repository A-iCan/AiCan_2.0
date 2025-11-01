import Link from "next/link";
import { notFound } from "next/navigation";

export default function Page({ 
  searchParams 
}: { 
  searchParams: { data?: string } 
}) {
  // Decode base64 story data
  let pages: { text: string; imageUrl?: string | null; audioData?: string | null }[] = [];
  let title = "Your Story";
  
  try {
    if (searchParams.data) {
      const decoded = Buffer.from(searchParams.data, "base64").toString("utf8");
      const storyData = JSON.parse(decoded);
      pages = storyData.pages || [];
      title = storyData.title || "Your Story";
    }
  } catch (error) {
    console.error("Failed to decode story data:", error);
  }

  if (!pages.length) {
    return notFound();
  }

  return (
    <main className="mx-auto max-w-2xl p-6 space-y-6">
      <header className="space-y-4 border-b pb-6">
        <h1 className="text-3xl font-bold text-gray-900">{title}</h1>
        <Link 
          href={process.env.NEXT_PUBLIC_GUMROAD_URL || "https://gumroad.com/l/aican-read"}
          target="_blank"
          rel="noreferrer noopener"
          className="inline-block rounded-lg bg-black text-white px-6 py-3 font-semibold hover:bg-gray-800 transition-colors"
        >
          Get the Illustrated PDF →
        </Link>
        <p className="text-sm text-gray-600">
          Enjoy beautifully illustrated storybooks with your subscription
        </p>
      </header>
      
      <section className="space-y-6">
        {pages.map((page, i) => (
          <article 
            key={i} 
            className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm"
          >
            <div className="flex items-start gap-4">
              <span className="flex-shrink-0 flex items-center justify-center w-8 h-8 rounded-full bg-gray-100 text-gray-700 font-semibold">
                {i + 1}
              </span>
              <p className="text-lg leading-relaxed text-gray-800">{page.text}</p>
            </div>
          </article>
        ))}
      </section>

      <footer className="border-t pt-6 text-center">
        <p className="text-gray-600 mb-4">
          Want more stories like this?
        </p>
        <Link 
          href={process.env.NEXT_PUBLIC_GUMROAD_URL || "https://gumroad.com/l/aican-read"}
          target="_blank"
          rel="noreferrer noopener"
          className="inline-block rounded-lg bg-black text-white px-6 py-3 font-semibold hover:bg-gray-800 transition-colors"
        >
          Subscribe on Gumroad →
        </Link>
      </footer>
    </main>
  );
}

