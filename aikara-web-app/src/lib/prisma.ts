/**
 * Prisma Client Singleton
 *
 * Production-grade Prisma client configuration following best practices:
 * - Singleton pattern to prevent connection pool exhaustion
 * - Development: Uses globalThis to handle Next.js hot reloading
 * - Production: Single instance for optimal performance
 *
 * References:
 * - https://www.prisma.io/docs/orm/more/help-and-troubleshooting/help-articles/nextjs-prisma-client-dev-practices
 * - https://www.digitalapplied.com/blog/prisma-orm-production-guide-nextjs
 */

import { PrismaClient } from '@prisma/client'

// PrismaClient is attached to the `global` object in development to prevent
// exhausting your database connection limit during hot reloading in development.
//
// Learn more:
// https://pris.ly/d/help/next-js-best-practices

const globalForPrisma = globalThis as unknown as {
  prisma: PrismaClient | undefined
}

export const prisma =
  globalForPrisma.prisma ??
  new PrismaClient({
    log: process.env.NODE_ENV === 'development' ? ['query', 'error', 'warn'] : ['error'],
    // Connection pool configuration for optimal performance
    // Adjust based on your deployment environment
    // Default: num_cpus * 2 + 1
    // Serverless: Start with connection_limit=1 and optimize upward
  })

if (process.env.NODE_ENV !== 'production') globalForPrisma.prisma = prisma

// Graceful shutdown handler
if (process.env.NODE_ENV === 'production') {
  process.on('beforeExit', async () => {
    await prisma.$disconnect()
  })
}

export default prisma
import { PrismaClient } from '@prisma/client';

const prisma =
  global.prisma ||
  new PrismaClient({
    log: process.env.NODE_ENV === 'development' ? ['query'] : [],
  });

if (process.env.NODE_ENV !== 'production') global.prisma = prisma;

export default prisma;
