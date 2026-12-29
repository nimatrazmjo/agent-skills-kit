# Zoneless component + HTTP test

A pending request keeps the app unstable: `TestBed.tick()` to send it, `flush`, then `await fixture.whenStable()`. Run: `ng test --watch=false`.

```ts
it('shows loading, then an error banner when the request fails', async () => {
  TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
  const http = TestBed.inject(HttpTestingController);
  const fixture = TestBed.createComponent(OrderList);
  const page: unknown = fixture.nativeElement; // typed any
  if (!(page instanceof HTMLElement)) throw new Error('no host element');

  TestBed.tick();
  expect(page.querySelector('[role=status]')?.textContent).toContain('Loading orders');

  http.expectOne('/api/orders?status=open').flush('boom', { status: 500, statusText: 'Server Error' });
  await fixture.whenStable();
  expect(page.querySelector('[role=alert]')).not.toBeNull();
  http.verify();
});
```
