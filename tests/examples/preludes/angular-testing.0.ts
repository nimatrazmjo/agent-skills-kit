import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';

declare function it(name: string, fn: () => Promise<void>): void;
declare function expect(value: unknown): { toContain(part: string): void; not: { toBeNull(): void } };

@Component({ selector: 'app-order-list', template: '' })
class OrderList {
  readonly title = 'Orders';
}
