import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../environments/environment';

interface Notification {
  id: number;
  message: string;
  link: string;
  is_read: boolean;
  created_at: string;
}

@Component({
  selector: 'app-notifications',
  template: `
    <h1>Notifications</h1>
    <table class="table">
      <thead>
        <tr>
          <th>Message</th>
          <th>Created</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        @for (n of notifications(); track n.id) {
          <tr>
            <td [class.bad]="!n.is_read">{{ n.message }}</td>
            <td>{{ n.created_at }}</td>
            <td>
              @if (!n.is_read) {
                <button class="btn btn-small" (click)="markRead(n)">Mark read</button>
              }
            </td>
          </tr>
        }
        @if (!notifications().length) {
          <tr>
            <td colspan="3" class="empty">No notifications.</td>
          </tr>
        }
      </tbody>
    </table>
  `,
})
export class NotificationsComponent implements OnInit {
  private http = inject(HttpClient);

  notifications = signal<Notification[]>([]);

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.http.get<Notification[]>(`${environment.apiUrl}/notifications/`).subscribe((n) => this.notifications.set(n));
  }

  markRead(n: Notification): void {
    this.http.post<Notification>(`${environment.apiUrl}/notifications/${n.id}/mark-read/`, {}).subscribe(() => this.load());
  }
}
