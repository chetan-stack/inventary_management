import { Component, OnInit, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from './auth/auth.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App implements OnInit {
  auth = inject(AuthService);

  ngOnInit(): void {
    // Refresh (token in localStorage but currentUser signal not yet populated): re-fetch /api/me/
    // so role-aware nav/pages have the role available without requiring a fresh login.
    if (this.auth.isAuthenticated() && !this.auth.currentUser()) {
      this.auth.loadCurrentUser().subscribe();
    }
  }

  logout(): void {
    this.auth.logout();
  }
}
