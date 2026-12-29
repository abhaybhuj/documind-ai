import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";

const mockFetch = vi.fn();

describe("DocuMind AI App", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", mockFetch);
    mockFetch.mockImplementation((url: string) => {
      if (url === "/api/health") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              status: "ok",
              app_name: "DocuMind AI",
              patram_mode: "demo",
              patram_model_id: "bharatgenai/Patram1.5-7B",
              embedding_provider: "local_hash_ngram",
              documents_count: 1,
              chunks_count: 3,
            }),
            { status: 200 }
          )
        );
      }
      if (url === "/api/analytics") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              total_documents: 1,
              ready_documents: 1,
              total_pages: 2,
              total_words: 150,
              total_chunks: 3,
              total_conversations: 0,
              total_queries: 0,
              grounded_queries: 0,
              abstained_queries: 0,
              avg_latency_ms: 0,
              patram_mode: "demo",
              embedding_provider: "local_hash_ngram",
            }),
            { status: 200 }
          )
        );
      }
      if (url === "/api/documents") {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: "doc1",
                filename: "sample.pdf",
                original_filename: "sample.pdf",
                file_size_bytes: 2048,
                page_count: 2,
                word_count: 150,
                chunk_count: 3,
                title: "Sample",
                author: "Author",
                status: "ready",
                created_at: new Date().toISOString(),
              },
            ]),
            { status: 200 }
          )
        );
      }
      if (url === "/api/conversations") {
        return Promise.resolve(new Response(JSON.stringify([]), { status: 200 }));
      }
      return Promise.resolve(new Response(JSON.stringify({}), { status: 200 }));
    });
  });

  it("renders dashboard KPIs and navigates to AI Workspace", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Document Intelligence Overview")).toBeInTheDocument();
    });
    expect(screen.getByText("sample.pdf")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^AI Workspace$/i }));
    expect(screen.getByText("Ask DocuMind AI")).toBeInTheDocument();
  });
});
