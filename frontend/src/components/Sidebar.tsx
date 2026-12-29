import React from "react";
import {
  BarChart3,
  BookOpen,
  FileText,
  LayoutDashboard,
  MessageSquare,
  Plus,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import type { ConversationOut, HealthOut } from "../types/api";

export type NavTab = "dashboard" | "chat" | "library" | "analytics";

interface SidebarProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  conversations: ConversationOut[];
  activeConversationId: string | null;
  onSelectConversation: (id: string) => void;
  onNewConversation: () => void;
  onDeleteConversation: (id: string) => void;
  health: HealthOut | null;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onSelectTab,
  conversations,
  activeConversationId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  health,
}) => {
  const navItems: { id: NavTab; label: string; icon: React.ReactNode }[] = [
    { id: "dashboard", label: "Dashboard", icon: <LayoutDashboard className="h-4 w-4" /> },
    { id: "chat", label: "AI Workspace", icon: <MessageSquare className="h-4 w-4" /> },
    { id: "library", label: "Document Library", icon: <FileText className="h-4 w-4" /> },
    { id: "analytics", label: "Analytics", icon: <BarChart3 className="h-4 w-4" /> },
  ];

  return (
    <aside className="flex h-full w-64 shrink-0 flex-col bg-navy-900 text-slate-200">
      <div className="flex items-center gap-3 border-b border-navy-800 px-5 py-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent-600 text-white shadow-sm">
          <BookOpen className="h-5 w-5" />
        </div>
        <div>
          <div className="text-sm font-semibold tracking-tight text-white">DocuMind AI</div>
          <div className="text-[11px] text-slate-400">Read, Then Retrieve</div>
        </div>
      </div>

      <nav className="space-y-1 px-3 py-4">
        {navItems.map((item) => {
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectTab(item.id)}
              className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-xs font-medium transition ${
                active
                  ? "bg-accent-600 text-white shadow-sm"
                  : "text-slate-300 hover:bg-navy-800 hover:text-white"
              }`}
            >
              {item.icon}
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="flex items-center justify-between border-t border-navy-800 px-4 pt-4 pb-2">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Conversations
        </span>
        <button
          type="button"
          onClick={() => {
            onNewConversation();
            onSelectTab("chat");
          }}
          title="New conversation"
          className="rounded p-1 text-slate-400 transition hover:bg-navy-800 hover:text-white"
        >
          <Plus className="h-3.5 w-3.5" />
        </button>
      </div>

      <div className="flex-1 space-y-1 overflow-y-auto px-3 pb-4">
        {conversations.length === 0 ? (
          <p className="px-2 py-3 text-xs text-slate-500">
            No conversations yet. Ask a question in AI Workspace.
          </p>
        ) : (
          conversations.map((conv) => {
            const selected = activeConversationId === conv.id && activeTab === "chat";
            return (
              <div
                key={conv.id}
                className={`group flex items-center justify-between rounded-lg px-2.5 py-2 text-xs transition ${
                  selected
                    ? "bg-navy-800 text-white"
                    : "text-slate-300 hover:bg-navy-800/60 hover:text-white"
                }`}
              >
                <button
                  type="button"
                  onClick={() => {
                    onSelectConversation(conv.id);
                    onSelectTab("chat");
                  }}
                  className="flex-1 truncate text-left"
                >
                  {conv.title}
                </button>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteConversation(conv.id);
                  }}
                  aria-label="Delete conversation"
                  className="ml-1 hidden rounded p-1 text-slate-400 hover:bg-navy-700 hover:text-red-300 group-hover:inline-flex"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            );
          })
        )}
      </div>

      <div className="border-t border-navy-800 bg-navy-950/60 px-4 py-3">
        <div className="flex items-center gap-2 text-xs font-medium text-white">
          <ShieldCheck className="h-4 w-4 text-emerald-400" />
          <span>BharatGen Patram 1.5</span>
        </div>
        <div className="mt-1 flex items-center justify-between text-[11px] text-slate-400">
          <span>Mode: {health?.patram_mode ?? "demo"}</span>
          <span className="inline-flex items-center gap-1">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            {health?.status === "ok" ? "Online" : "Connecting"}
          </span>
        </div>
      </div>
    </aside>
  );
};
