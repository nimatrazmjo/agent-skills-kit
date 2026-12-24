import { DatePipe } from '@angular/common';
import { Component, Injectable, inject, input } from '@angular/core';
import { rxResource } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { type Observable, of } from 'rxjs';

type OrderStatus = 'open' | 'closed';
interface Order {
  id: string;
  number: string;
  createdAt: string;
}

@Injectable({ providedIn: 'root' })
class OrdersApi {
  list(params: { status: OrderStatus }): Observable<Order[]> {
    return of([{ id: params.status, number: 'A-1', createdAt: '2026-01-01' }]);
  }
}

@Component({ selector: 'app-order-list-skeleton', template: '' })
class OrderListSkeleton {
  readonly rows = input(3);
}

@Component({ selector: 'app-error-banner', template: '{{ error().message }}' })
class ErrorBanner {
  readonly error = input.required<Error>();
}
