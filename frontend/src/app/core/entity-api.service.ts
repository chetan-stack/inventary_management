import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

export interface EntityApi<T> {
  list(): Observable<T[]>;
  get(id: number): Observable<T>;
  create(data: Partial<T>): Observable<T>;
  update(id: number, data: Partial<T>): Observable<T>;
  delete(id: number): Observable<void>;
}

/** Factory for typed CRUD clients over any DRF resource, e.g. api.forResource<Customer>('customers'). */
@Injectable({ providedIn: 'root' })
export class EntityApiFactory {
  private http = inject(HttpClient);

  forResource<T>(resourcePath: string): EntityApi<T> {
    const base = `${environment.apiUrl}/${resourcePath}/`;
    const http = this.http;
    return {
      list: () => http.get<T[]>(base),
      get: (id: number) => http.get<T>(`${base}${id}/`),
      create: (data: Partial<T>) => http.post<T>(base, data),
      update: (id: number, data: Partial<T>) => http.patch<T>(`${base}${id}/`, data),
      delete: (id: number) => http.delete<void>(`${base}${id}/`),
    };
  }
}
