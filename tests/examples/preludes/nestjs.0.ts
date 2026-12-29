import {
  type ArgumentsHost,
  BadRequestException,
  Catch,
  type ExceptionFilter,
  type INestApplication,
  type Provider,
  type ValidationError,
  ValidationPipe,
} from '@nestjs/common';
import { APP_FILTER, APP_PIPE } from '@nestjs/core';

@Catch()
class ProblemDetailsFilter implements ExceptionFilter {
  catch(exception: unknown, host: ArgumentsHost): void {
    console.error(exception, host.getType());
  }
}
const toValidationError = (errors: ValidationError[]): BadRequestException => new BadRequestException({ errors });
declare const app: INestApplication;
