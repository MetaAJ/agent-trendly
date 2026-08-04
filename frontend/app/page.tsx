"use client";

import { useEffect, useRef, useState } from "react";

type Message = { role: "user" | "assistant"; content: string };
type ChatResponse = { conversation_id: string; reply: string; tool_trace: string[] };

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
const starters = [
  "Where is my order with id and email.",
  "How long does a UPI refund take?",
  "I want to return my order.",
];

function formatInlineText(text: string) {
  return text.split(/(\*\*.*?\*\*)/g).map((part, index) => {
    const isBold = part.startsWith("**") && part.endsWith("**");

    return isBold ? <strong key={index}>{part.slice(2, -2)}</strong> : part;
  });
}

function MessageContent({ content }: { content: string }) {
  return content.split("\n").map((line, index) => {
    const bulletMatch = line.match(/^\s*[-*]\s+(.+)$/);

    if (!line.trim()) {
      return <br key={index} />;
    }

    return (
      <p className="message-text" key={index}>
        {bulletMatch ? "• " : ""}
        {formatInlineText(bulletMatch?.[1] ?? line)}
      </p>
    );
  });
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([{ role: "assistant", content: "Hi, I’m Agent Trendly, I can help with orders, returns, exchanges, shipping, and policy questions." }]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const chatRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    chatRef.current?.scrollTo({
      top: chatRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages, isLoading]);

  async function sendMessage(suggestedMessage?: string) {
    const message = (suggestedMessage ?? input).trim();
    if (!message || isLoading) return;
    setError(null);
    setMessages((current) => [...current, { role: "user", content: message }]);
    setInput("");
    setIsLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/chat`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message, conversation_id: conversationId }) });
      if (!response.ok) {
        const errorBody = await response.json().catch(() => null) as { detail?: string } | null;
        throw new Error(errorBody?.detail ?? "The support service is unavailable. Please try again.");
      }
      const data = (await response.json()) as ChatResponse;
      setConversationId(data.conversation_id);
      setMessages((current) => [...current, { role: "assistant", content: data.reply }]);
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Something went wrong.");
    } finally { setIsLoading(false); }
  }

  function startOver() {
    setConversationId(null); setError(null);
    setMessages([{ role: "assistant", content: "Hi, I’m Agent Trendly, I can help with orders, returns, exchanges, shipping, and policy questions." }]);
  }

  return <main className="shell"><section className="app">
    <header className="header"><div><p className="eyebrow">AGENT TRENDLY</p><h1>How can we help?</h1><p className="subtle">Orders, returns, exchanges, shipping, and policy support.</p></div><button className="secondary-button" onClick={startOver} type="button">New chat</button></header>
    <div className="chat" aria-live="polite" ref={chatRef}>
      {messages.map((message, index) => <article className={`message ${message.role}`} key={`${message.role}-${index}`}><span className="avatar">{message.role === "assistant" ? "T" : "You"}</span><div><MessageContent content={message.content} /></div></article>)}
      {isLoading && <article className="message assistant"><span className="avatar">T</span><p className="typing">Checking the details<span>.</span><span>.</span><span>.</span></p></article>}
    </div>
    {error && <p className="error">{error}</p>}
    <div className="starters">{starters.map((starter) => <button key={starter} onClick={() => void sendMessage(starter)} type="button">{starter}</button>)}</div>
    <form className="composer" onSubmit={(event) => { event.preventDefault(); void sendMessage(); }}><input aria-label="Message Agent Trendly" disabled={isLoading} onChange={(event) => setInput(event.target.value)} placeholder="Ask about an order, return, exchange, or policy..." value={input}/><button disabled={isLoading || !input.trim()} type="submit">Send</button></form>
    <p className="disclaimer">Your order is only discussed after verification. Never share bank or card details in chat.</p>
  </section></main>;
}
