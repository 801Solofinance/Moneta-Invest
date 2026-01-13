# Moneta - Investment Portfolio Tracker

## Overview

Moneta is a fintech-style investment portfolio tracking application with multi-regional support. It allows users to manage deposits, withdrawals, and investments across different Latin American regions (Colombia, Peru, Dominican Republic, Mexico). The app features a dark-themed financial dashboard with portfolio visualization, transaction history, and user authentication.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Framework**: React 18 with TypeScript
- **Routing**: Wouter (lightweight React router)
- **State Management**: TanStack React Query for server state
- **Styling**: Tailwind CSS with custom fintech dark theme (deep blues and emeralds)
- **UI Components**: shadcn/ui component library (New York style variant)
- **Charts**: Recharts for financial visualizations (area charts, pie charts)
- **Forms**: React Hook Form with Zod validation

### Backend Architecture
- **Runtime**: Node.js with Express.js
- **Language**: TypeScript (ES modules)
- **Build Tool**: esbuild for server bundling, Vite for client
- **Session Management**: express-session with MemoryStore (development) / connect-pg-simple (production ready)

### Data Storage
- **Database**: PostgreSQL with Drizzle ORM
- **Schema Location**: `shared/schema.ts` - contains users, transactions, and investments tables
- **Migrations**: Drizzle Kit for schema migrations (`npm run db:push`)

### Authentication
- Session-based authentication stored in memory (MemoryStore)
- Simple username/password verification (passwords stored as plaintext - needs improvement for production)
- Admin flag on user records for administrative access

### API Structure
- REST API endpoints under `/api/*`
- Routes defined in `server/routes.ts`
- Shared route definitions with Zod schemas in `shared/routes.ts`
- Key endpoints: `/api/login`, `/api/register`, `/api/me`, transaction and investment CRUD

### Key Design Patterns
- **Monorepo Structure**: Client code in `client/`, server in `server/`, shared types in `shared/`
- **Path Aliases**: `@/` for client source, `@shared/` for shared code
- **Storage Interface**: `IStorage` interface in `server/storage.ts` abstracts database operations
- **Type Safety**: Drizzle-Zod for automatic schema-to-validation generation

## External Dependencies

### Database
- **PostgreSQL**: Primary database, connection via `DATABASE_URL` environment variable
- **Drizzle ORM**: Type-safe database queries and migrations

### UI Libraries
- **Radix UI**: Accessible component primitives (dialogs, dropdowns, forms, etc.)
- **Recharts**: Financial chart visualizations
- **Lucide React**: Icon library
- **date-fns**: Date formatting utilities

### Development Tools
- **Vite**: Frontend development server with HMR
- **esbuild**: Fast production bundling for server
- **tsx**: TypeScript execution for development

### Regional Configuration
The app supports multiple Latin American regions with region-specific:
- Currency symbols and formatting (COP, PEN, DOP, MXN)
- Bank transfer information for deposits
- Crypto wallet (USDT BEP20) for cross-region payments