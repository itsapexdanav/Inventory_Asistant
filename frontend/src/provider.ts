export function providerLabel(provider?: string): string {
  return { groq: "Groq", ollama: "Local Qwen", gemini: "Gemini" }[provider ?? "gemini"] ?? provider ?? "LLM";
}
