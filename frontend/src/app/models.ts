export interface SessionSummary { id: string; title: string; updated_at: string; }
export interface SourceItem { filename: string; chunk_index: number; content: string; score: number; }
export interface ToolCall { name: string; arguments: Record<string, unknown>; result: unknown; }
export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  sources?: SourceItem[];
  tool_calls?: ToolCall[];
}
export interface ChatSession extends SessionSummary { messages: ChatMessage[]; }
