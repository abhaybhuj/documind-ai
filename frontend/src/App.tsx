import { useCallback, useEffect, useState } from "react";
import { api } from "./api/client";
import { AnalyticsView } from "./components/AnalyticsView";
import { ChatWorkspaceView } from "./components/ChatWorkspaceView";
import { DashboardView } from "./components/DashboardView";
import { DocumentLibraryView } from "./components/DocumentLibraryView";
import { type NavTab, Sidebar } from "./components/Sidebar";
import type {
  AnalyticsOut,
  ConversationDetailOut,
  ConversationOut,
  DocumentOut,
  HealthOut,
} from "./types/api";

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>("dashboard");
  const [health, setHealth] = useState<HealthOut | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsOut | null>(null);
  const [documents, setDocuments] = useState<DocumentOut[]>([]);
  const [conversations, setConversations] = useState<ConversationOut[]>([]);
  const [activeConversation, setActiveConversation] =
    useState<ConversationDetailOut | null>(null);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [isSending, setIsSending] = useState(false);

  const refreshAll = useCallback(async () => {
    const [h, a, docs, convs] = await Promise.all([
      api.health(),
      api.analytics(),
      api.listDocuments(),
      api.listConversations(),
    ]);
    setHealth(h);
    setAnalytics(a);
    setDocuments(docs);
    setConversations(convs);
  }, []);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  const handleUpload = async (files: File[]) => {
    setIsUploading(true);
    try {
      await api.uploadDocuments(files);
      await refreshAll();
    } finally {
      setIsUploading(false);
    }
  };

  const handleLoadSamples = async () => {
    setIsUploading(true);
    try {
      await api.loadSamples();
      await refreshAll();
    } finally {
      setIsUploading(false);
    }
  };

  const handleDeleteDocument = async (id: string) => {
    await api.deleteDocument(id);
    setSelectedDocIds((prev) => prev.filter((d) => d !== id));
    await refreshAll();
  };

  const handleSelectConversation = async (id: string) => {
    const detail = await api.getConversation(id);
    setActiveConversation(detail);
  };

  const handleDeleteConversation = async (id: string) => {
    await api.deleteConversation(id);
    if (activeConversation?.id === id) {
      setActiveConversation(null);
    }
    await refreshAll();
  };

  const handleSendMessage = async (query: string) => {
    setIsSending(true);
    try {
      const resp = await api.chat({
        query,
        conversation_id: activeConversation?.id ?? null,
        document_ids: selectedDocIds.length > 0 ? selectedDocIds : null,
      });
      const updated = await api.getConversation(resp.conversation_id);
      setActiveConversation(updated);
      await refreshAll();
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-50">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        conversations={conversations}
        activeConversationId={activeConversation?.id ?? null}
        onSelectConversation={(id) => void handleSelectConversation(id)}
        onNewConversation={() => setActiveConversation(null)}
        onDeleteConversation={(id) => void handleDeleteConversation(id)}
        health={health}
      />

      <main className="flex-1 overflow-y-auto p-6 lg:p-8">
        {activeTab === "dashboard" && (
          <DashboardView
            analytics={analytics}
            documents={documents}
            isUploading={isUploading}
            onUpload={handleUpload}
            onLoadSamples={handleLoadSamples}
            onOpenChat={() => setActiveTab("chat")}
            onOpenLibrary={() => setActiveTab("library")}
          />
        )}

        {activeTab === "chat" && (
          <ChatWorkspaceView
            documents={documents}
            selectedDocIds={selectedDocIds}
            onToggleDocFilter={(docId) =>
              setSelectedDocIds((prev) =>
                prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
              )
            }
            onClearDocFilter={() => setSelectedDocIds([])}
            conversation={activeConversation}
            isSending={isSending}
            onSendMessage={handleSendMessage}
          />
        )}

        {activeTab === "library" && (
          <DocumentLibraryView
            documents={documents}
            onDelete={handleDeleteDocument}
            onAskDocument={(docId) => {
              setSelectedDocIds([docId]);
              setActiveTab("chat");
            }}
          />
        )}

        {activeTab === "analytics" && (
          <AnalyticsView analytics={analytics} documents={documents} />
        )}
      </main>
    </div>
  );
}

export default App;
