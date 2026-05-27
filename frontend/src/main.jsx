import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import { Send, LoaderCircle, FileText } from "lucide-react";
import "./styles.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

function App() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  async function askQuestion(event) {
    event.preventDefault();

    const cleanQuestion = question.trim();
    if (!cleanQuestion || isLoading) return;

    setIsLoading(true);
    setError("");
    setAnswer("");
    setSources([]);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ question: cleanQuestion }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Erreur pendant la generation de la reponse.");
      }

      setAnswer(data.answer);
      setSources(data.sources || []);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="app">
      <section className="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">LLM + RAG</p>
            <h1>AISmartSupport - Knowledge Assistant</h1>
          </div>
          <div className="status">
            <FileText size={18} aria-hidden="true" />
            <span>PDF knowledge base</span>
          </div>
        </header>

        <section className="answer-panel" aria-live="polite">
          {error && <div className="error">{error}</div>}
          {!error && !answer && (
            <div className="empty-state">
              Pose une question sur les documents internes.
            </div>
          )}
          {answer && (
            <>
              <div className="answer">{answer}</div>
              {sources.length > 0 && (
                <div className="sources">
                  <span>Sources</span>
                  {sources.map((source) => (
                    <code key={source}>{source}</code>
                  ))}
                </div>
              )}
            </>
          )}
        </section>

        <form className="composer" onSubmit={askQuestion}>
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ecris ta question..."
            rows={3}
          />
          <button type="submit" disabled={isLoading || !question.trim()} aria-label="Envoyer">
            {isLoading ? <LoaderCircle className="spin" size={22} /> : <Send size={22} />}
          </button>
        </form>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
