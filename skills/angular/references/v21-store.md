# v21 store service (instead of experimental `rxResource`)

`switchMap` drops stale responses; refresh keeps data; a new filter shows the skeleton. Provide it on the route or page; call `load(status)` on input change and again to retry or refresh. Template: `@switch (store.state().status)`; in `ok`, set `aria-busy` from `refreshing` and show `refreshError` beside the data.

```ts
type OrdersState =
  | { status: 'loading' }
  | { status: 'ok'; data: Order[]; refreshing: boolean; refreshError?: Error }
  | { status: 'error'; error: Error };

@Injectable()
export class OrdersStore {
  private readonly api = inject(OrdersApi);
  private readonly requests = new Subject<OrderStatus>();
  private readonly _state = signal<OrdersState>({ status: 'loading' });
  readonly state = this._state.asReadonly();
  private current: OrderStatus | undefined;

  constructor() {
    this.requests
      .pipe(
        switchMap((status) =>
          this.api.list({ status }).pipe(
            map((data): OrdersState => ({ status: 'ok', data, refreshing: false })),
            // inside switchMap, so one failure doesn't end the stream
            catchError((cause: unknown) =>
              of<OrdersState>({ status: 'error', error: new Error('Could not load orders', { cause }) }),
            ),
          ),
        ),
        takeUntilDestroyed(),
      )
      .subscribe((next) => {
        this._state.update((prev) =>
          next.status === 'error' && prev.status === 'ok'
            ? { ...prev, refreshing: false, refreshError: next.error }
            : next,
        );
      });
  }

  load(status: OrderStatus): void {
    const sameView = status === this.current;
    this.current = status;
    this._state.update((s) => (sameView && s.status === 'ok' ? { ...s, refreshing: true } : { status: 'loading' }));
    this.requests.next(status);
  }
}
```
