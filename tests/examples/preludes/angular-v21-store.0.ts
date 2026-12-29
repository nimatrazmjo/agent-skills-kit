import { Injectable, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { type Observable, Subject, catchError, map, of, switchMap } from 'rxjs';

type OrderStatus = 'open' | 'closed';
interface Order {
  id: string;
}

@Injectable({ providedIn: 'root' })
class OrdersApi {
  list(params: { status: OrderStatus }): Observable<Order[]> {
    return of([{ id: params.status }]);
  }
}
