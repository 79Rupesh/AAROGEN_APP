FROM node:24.19.0-bookworm-slim AS build
WORKDIR /portal
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build
FROM nginx:1.30-alpine
COPY --from=build /portal/dist /usr/share/nginx/html
RUN printf 'server { listen 8080; root /usr/share/nginx/html; location / { try_files $uri $uri/ /index.html; } }\n' >/etc/nginx/conf.d/default.conf
HEALTHCHECK CMD wget -q -O - http://127.0.0.1:8080/login | grep -q 'id="root"'
