# TEST ONLY. Lockfile contains Prisma 7 and NestJS 12. Node 24 is required.
FROM node:24.19.0-bookworm-slim AS base
WORKDIR /srv/app
ENV PRISMA_HIDE_UPDATE_MESSAGE=1 CHECKPOINT_DISABLE=1
RUN apt-get update && apt-get install -y --no-install-recommends openssl ca-certificates && rm -rf /var/lib/apt/lists/*

FROM base AS build
COPY package.json package-lock.json tsconfig.json prisma.config.ts ./
COPY prisma/ prisma/
RUN npm ci --no-audit --no-fund
COPY src/ src/
RUN npm run build && npm prune --omit=dev --no-audit --no-fund

FROM base AS runtime
ENV NODE_ENV=production
COPY --from=build /srv/app/package.json ./
COPY --from=build /srv/app/dist ./dist
COPY --from=build /srv/app/node_modules ./node_modules
USER node
EXPOSE 4000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=4 CMD ["node","-e","fetch('http://127.0.0.1:'+(process.env.NEST_PORT||8100)+'/api/v1/health',{signal:AbortSignal.timeout(3000)}).then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"]
CMD ["node","dist/main.js"]
