import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../environments/environment';

interface ScheduleSuggestion {
  work_order_id: number;
  po_number: string;
  drawing_no: string;
  suggested_work_center_id: number;
  suggested_work_center_name: string;
  suggested_date: string;
}

interface ScheduleSuggestionsResponse {
  suggestions: ScheduleSuggestion[];
}

@Component({
  selector: 'app-schedule-suggestions',
  template: `
    <h1>Schedule Suggestions</h1>
    <table class="table">
      <thead>
        <tr>
          <th>PO Number</th>
          <th>Drawing</th>
          <th>Suggested Work Center</th>
          <th>Suggested Date</th>
        </tr>
      </thead>
      <tbody>
        @for (s of suggestions(); track s.work_order_id) {
          <tr>
            <td>{{ s.po_number }}</td>
            <td>{{ s.drawing_no }}</td>
            <td>{{ s.suggested_work_center_name }}</td>
            <td>{{ s.suggested_date }}</td>
          </tr>
        }
        @if (!suggestions().length) {
          <tr>
            <td colspan="4" class="empty">No scheduling suggestions right now.</td>
          </tr>
        }
      </tbody>
    </table>
  `,
})
export class ScheduleSuggestionsComponent implements OnInit {
  private http = inject(HttpClient);

  suggestions = signal<ScheduleSuggestion[]>([]);

  ngOnInit(): void {
    this.http.get<ScheduleSuggestionsResponse>(`${environment.apiUrl}/schedule-suggestions/`).subscribe((res) => {
      this.suggestions.set(res.suggestions);
    });
  }
}
