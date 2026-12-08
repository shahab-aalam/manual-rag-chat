import { Component, ElementRef, OnInit, ViewChild } from '@angular/core';
import { ApiService } from './api.service';
import { ChatMessage, ChatSession, SessionSummary } from './models';

@Component({
  selector: 'app-root',
  templateUrl: './app.component.html'
})
export class AppComponent implements OnInit {
  sessions: SessionSummary[] = [];
  active: ChatSession | null = null;
  prompt = '';
  selectedFiles: File[] = [];
  uploadedFiles: { document_id: string; filename: string }[] = [];
  busy = false;
  uploading = false;
  error = '';
  @ViewChild('fileInput') fileInput?: ElementRef<HTMLInputElement>;
  @ViewChild('messageEnd') messageEnd?: ElementRef<HTMLDivElement>;

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    // Restore saved chats first. Do not create a new session on every page refresh.
    this.loadWorkspace();
  }

  private loadWorkspace(): void {
    this.api.sessions().subscribe({
      next: items => {
        this.sessions = items || [];
        if (this.sessions.length) {
          this.openSession(this.sessions[0]);
        } else {
          this.createChat();
        }
      },
      error: e => this.showError(e)
    });
  }

  refreshSessions(): void {
    this.api.sessions().subscribe({
      next: items => this.sessions = items || [],
      error: e => this.showError(e)
    });
  }

  createChat(): void {
    if (this.busy) return;
    this.api.createSession().subscribe({
      next: s => {
        this.active = s;
        this.uploadedFiles = [];
        this.selectedFiles = [];
        this.prompt = '';
        this.error = '';
        const summary: SessionSummary = {
          id: s.id, title: s.title, updated_at: s.updated_at
        };
        this.sessions = [summary, ...this.sessions.filter(x => x.id !== s.id)];
      },
      error: e => this.showError(e)
    });
  }

  openSession(item: SessionSummary): void {
    this.api.getSession(item.id).subscribe({
      next: s => {
        this.active = s;
        this.selectedFiles = [];
        this.uploadedFiles = [];
        this.prompt = '';
        this.error = '';
        this.apiDocuments(s.id);
      },
      error: e => this.showError(e)
    });
  }

  apiDocuments(id: string): void {
    this.api.documents(id).subscribe({
      next: x => this.uploadedFiles = x || [],
      error: () => this.uploadedFiles = []
    });
  }

  clearAll(): void {
    if (!confirm('Clear all chat sessions and their indexed documents?')) return;
    this.api.clearSessions().subscribe({
      next: () => {
        this.sessions = [];
        this.active = null;
        this.uploadedFiles = [];
        this.selectedFiles = [];
        this.createChat();
      },
      error: e => this.showError(e)
    });
  }

  removeSession(event: MouseEvent, id: string): void {
    event.stopPropagation();
    if (!confirm('Delete this chat?')) return;

    const wasActive = this.active?.id === id;
    this.api.deleteSession(id).subscribe({
      next: () => {
        // Update the sidebar only after the backend confirms deletion.
        this.sessions = this.sessions.filter(item => item.id !== id);

        if (wasActive) {
          this.active = null;
          this.uploadedFiles = [];
          this.selectedFiles = [];
          if (this.sessions.length) {
            this.openSession(this.sessions[0]);
          } else {
            this.createChat();
          }
        }
      },
      error: e => this.showError(e)
    });
  }

  chooseFiles(event: Event): void {
    const input = event.target as HTMLInputElement;
    const incoming = Array.from(input.files || []);
    const valid = incoming.filter(f => f.name.toLowerCase().endsWith('.txt') && f.size <= 5 * 1024 * 1024);
    if (valid.length !== incoming.length) this.error = 'Only TXT files up to 5 MB each are supported.';
    this.selectedFiles = [...this.selectedFiles, ...valid];
    input.value = '';
  }

  removeSelected(index: number): void { this.selectedFiles.splice(index, 1); }

  uploadFiles(): void {
    if (!this.active || !this.selectedFiles.length || this.uploading) return;
    this.uploading = true;
    this.error = '';
    this.api.upload(this.active.id, this.selectedFiles).subscribe({
      next: result => {
        this.uploadedFiles = [...this.uploadedFiles, ...result.uploaded];
        this.selectedFiles = [];
        this.uploading = false;
      },
      error: e => { this.uploading = false; this.showError(e); }
    });
  }

  send(): void {
    const text = this.prompt.trim();
    if (!this.active || !text || this.busy) return;
    if (this.selectedFiles.length) {
      this.error = 'Upload or remove the selected files before sending your message.';
      return;
    }

    const sessionId = this.active.id;
    this.active.messages.push({ role: 'user', content: text });
    this.prompt = '';
    this.busy = true;
    this.error = '';

    this.api.send(sessionId, text).subscribe({
      next: result => {
        if (this.active?.id === sessionId) {
          this.active.messages.push({
            role: 'assistant',
            content: result.answer,
            sources: result.sources || [],
            tool_calls: result.tool_calls || []
          });
          this.scrollToBottom();
        }
        this.busy = false;
        this.refreshSessions();
      },
      error: e => {
        if (this.active?.id === sessionId) this.active.messages.pop();
        this.busy = false;
        this.prompt = text;
        this.showError(e);
      }
    });
  }

  onKeydown(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      this.send();
    }
  }

  private scrollToBottom(): void {
    setTimeout(() => this.messageEnd?.nativeElement.scrollIntoView({ behavior: 'smooth' }), 50);
  }

  showError(error: any): void {
    this.error = error?.error?.detail || error?.message ||
      'Something went wrong. Check that the backend and Ollama are running.';
  }

  trackById(_: number, item: SessionSummary): string { return item.id; }
  trackByIndex(index: number): number { return index; }
}
