import { Controller, Get } from '@nestjs/common';

@Controller('users')
export class UsersController {
  @Get()
  list(): { data: { id: string }[]; total: number } {
    return { data: [], total: 0 };
  }
}
