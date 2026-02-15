const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

export async function requestGenerateAnimation(prompt: string): Promise<{ video_path: string }>{
  const url = `${BACKEND_URL}/generate-animation?prompt=${encodeURIComponent(prompt)}`;
  const res = await fetch(url, { method: "POST" });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`Failed to generate animation: ${text}`);
  }
  return res.json();
}