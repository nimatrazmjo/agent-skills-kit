import { useActionState } from 'react';
import { useFormStatus } from 'react-dom';
import { z } from 'zod';
import { api } from './_common.js';
declare function toFormErrors(e: unknown): Pick<NewOrderState, 'errors' | 'formError'>;
