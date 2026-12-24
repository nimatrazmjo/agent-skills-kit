import { type ArgumentsHost, Catch, type ExceptionFilter, type INestApplication, ValidationPipe } from '@nestjs/common';

@Catch()
class ProblemDetailsFilter implements ExceptionFilter {
  catch(exception: unknown, host: ArgumentsHost): void {
    console.error(exception, host.getType());
  }
}
declare const app: INestApplication;
