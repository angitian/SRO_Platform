# Multi-stage Dockerfile for Next.js frontend with PostgreSQL client
FROM node:18-alpine AS base

# Install dependencies only when needed
FROM base AS deps
RUN apk add --no-cache libc6-compat postgresql-client
WORKDIR /app

# Install dependencies based on the preferred package manager
# npm ci — installs exactly from package-lock.json for reproducible builds
COPY package.json package-lock.json* ./
RUN npm ci

# Rebuild the source code only when needed
FROM base AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .

# Set environment variables for build
# BACKEND_URL is baked into next.config rewrites() at build time (runtime env
# does NOT re-evaluate rewrites) — it must be a build ARG for the proxy to
# reach the backend container.
#
# IMPORTANT: NEXT_PUBLIC_API_URL and NEXT_PUBLIC_WS_URL MUST default to empty.
# A non-empty default (e.g. http://localhost/api) gets baked into the client
# bundle and causes:
#   1. CSP violations (cross-origin fetch blocked by connect-src)
#   2. Double /api path (http://localhost/api + /api/v1 = /api/api/v1)
#   3. Wrong host for remote users (localhost = their machine, not the server)
# Empty default → client uses relative paths (/api/v1/...) → same-origin
# through nginx proxy. Only set non-empty if frontend is served from a
# different origin than the API (and add that origin to CSP connect-src).
ARG NEXT_PUBLIC_API_URL=
ARG NEXT_PUBLIC_WS_URL=
ARG BACKEND_URL=http://backend:8000
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}
ENV NEXT_PUBLIC_WS_URL=${NEXT_PUBLIC_WS_URL}
ENV BACKEND_URL=${BACKEND_URL}

RUN npm run build

# Production image, copy all the files and run next
FROM base AS runner
WORKDIR /app

ENV NODE_ENV production
ENV NEXT_TELEMETRY_DISABLED 1

RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

COPY --from=builder /app/public ./public
# Set the correct permission for prerender cache
RUN mkdir .next
RUN chown nextjs:nodejs .next

# Automatically leverage output traces to reduce image size
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE 3000

ENV PORT 3000
ENV HOSTNAME "0.0.0.0"

CMD ["node", "server.js"]
