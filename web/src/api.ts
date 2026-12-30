export type Citation = { id: string; source: string; url: string };

export type Answer = {
  answer: string;
  citations: Citation[];
  confidence: "high" | "medium" | "low";
};

export async function ask(question: string): Promise<Answer> {
  const res = await fetch("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!res.ok) {
    throw new Error(`ask failed: ${res.status} ${await res.text()}`);
  }
  return res.json();
}
