import { ArgumentsHost, Catch, ExceptionFilter, HttpException } from '@nestjs/common';

@Catch(HttpException)
export class ApiErrorFilter implements ExceptionFilter {
  catch(error: HttpException, host: ArgumentsHost): void {
    const status = error.getStatus();
    host.switchToHttp().getResponse().status(status).json({ code: `HTTP_${status}`, message: error.message });
  }
}
