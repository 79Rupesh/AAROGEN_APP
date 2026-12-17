# AAROGEN NESTJS CONTAINER VERIFICATION

14 December 2026 · TEST ONLY · Production BLOCKED

## Node and Prisma

The missing build context is supplied by `backend-nest/Dockerfile` and `.dockerignore`. Node 24.19.0 satisfies package.json's >=24 and <25 engine constraint. The lockfile was retained. The build installs the locked dependency tree, generates Prisma 7.10.1 from the checked-in schema, runs TypeScript and prunes development dependencies. The runtime copies dist, the module manifest and runtime modules, runs under the node account and probes the actual health controller. No database connection string is baked into the image.

`backend-nest/src/main.ts` retains localhost:8100 as the default. The internal container bind requires both testing and TEST_ONLY. The port is validated. `src/database.ts` rejects a writable, elevated, context-contaminated or incorrect reader. Auth endpoints are never routed to Nest. The health-only process does not receive a JWT signing secret.

Local `npm.cmd run build` exited 0. The staging smoke starts `node dist/main.js` on an ephemeral loopback port with the scoped reader. The image build and container listener remain unverified until the Docker backend runs. A successful host build does not prove the Linux install, image healthcheck or service discovery.
