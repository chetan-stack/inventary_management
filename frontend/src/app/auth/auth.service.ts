import { Injectable, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, switchMap, tap } from 'rxjs';
import { environment } from '../../environments/environment';

export interface CurrentUser {
  id: number;
  username: string;
  email: string;
  role: string;
  role_display: string;
}

const ACCESS_KEY = 'access';
const REFRESH_KEY = 'refresh';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private http = inject(HttpClient);
  private router = inject(Router);

  currentUser = signal<CurrentUser | null>(null);

  login(username: string, password: string): Observable<CurrentUser> {
    return this.http
      .post<{ access: string; refresh: string }>(`${environment.apiUrl}/token/`, { username, password })
      .pipe(
        tap((tokens) => {
          localStorage.setItem(ACCESS_KEY, tokens.access);
          localStorage.setItem(REFRESH_KEY, tokens.refresh);
        }),
        switchMap(() => this.http.get<CurrentUser>(`${environment.apiUrl}/me/`)),
        tap((user) => this.currentUser.set(user)),
      );
  }

  /** Re-fetches /api/me/ and populates currentUser — used on app startup when a token already exists. */
  loadCurrentUser(): Observable<CurrentUser> {
    return this.http.get<CurrentUser>(`${environment.apiUrl}/me/`).pipe(tap((user) => this.currentUser.set(user)));
  }

  logout(): void {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    this.currentUser.set(null);
    this.router.navigate(['/login']);
  }

  isAuthenticated(): boolean {
    return !!localStorage.getItem(ACCESS_KEY);
  }

  getAccessToken(): string | null {
    return localStorage.getItem(ACCESS_KEY);
  }
}
