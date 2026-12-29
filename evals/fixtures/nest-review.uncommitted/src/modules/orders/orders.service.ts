import { Injectable } from '@nestjs/common';

import { OrdersRepo } from './orders.repo';

@Injectable()
export class OrdersService {
  constructor(private readonly repo: OrdersRepo) {}

  get(id: string) {
    return this.repo.findById(id);
  }

  async place(userId: string, sku: string) {
    await this.repo.insertOrder(userId, sku);
    await this.repo.decrementStock(sku);
  }
}
