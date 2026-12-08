import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { ChatSession, SessionSummary } from './models';

const API = 'http://localhost:8000/api';

@Injectable({ providedIn: 'root' })
export class ApiService {
  constructor(private http: HttpClient) {}
  sessions(): Observable<SessionSummary[]> { return this.http.get<SessionSummary[]>(`${API}/sessions`); }
  createSession(): Observable<ChatSession> { return this.http.post<ChatSession>(`${API}/sessions`, {}); }
  getSession(id: string): Observable<ChatSession> { return this.http.get<ChatSession>(`${API}/sessions/${id}`); }
  deleteSession(id: string): Observable<unknown> { return this.http.delete(`${API}/sessions/${id}`); }
  clearSessions(): Observable<unknown> { return this.http.delete(`${API}/sessions`); }
  documents(id: string): Observable<{ document_id: string; filename: string }[]> {
    return this.http.get<{ document_id: string; filename: string }[]>(`${API}/sessions/${id}/documents`);
  }
  upload(id: string, files: File[]): Observable<any> {
    const data = new FormData();
    files.forEach(file => data.append('files', file, file.name));
    return this.http.post(`${API}/sessions/${id}/documents`, data);
  }
  send(id: string, message: string): Observable<any> {
    return this.http.post(`${API}/chat`, { session_id: id, message });
  }
}
