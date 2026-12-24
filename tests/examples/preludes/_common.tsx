// Shared stubs for the React examples (not a skill block).
import { z } from 'zod';

export type OrderStatus = 'open' | 'closed';
export const Order = z.object({ id: z.string(), number: z.string() });
export const OrderPage = z.object({ items: z.array(Order) });
export type OrderPage = z.infer<typeof OrderPage>;
export type Load<T> = { status: 'idle' } | { status: 'loading' } | { status: 'ok'; data: T } | { status: 'error'; error: Error };

export const api = {
  orders: {
    list: async (p: { status: OrderStatus }): Promise<unknown> => Promise.resolve({ items: [{ id: p.status, number: 'A-1' }] }),
    create: async (o: { email: string }): Promise<void> => {
      console.log('created', o.email);
      return Promise.resolve();
    },
  },
};

export function ErrorBanner({ error }: { error: Error }) {
  return <p role="alert">{error.message}</p>;
}
