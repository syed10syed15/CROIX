FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY . .
ARG VITE_API_URL=http://localhost:8000/api/v1
ARG VITE_REQUIRE_AUTH=true
ENV VITE_API_URL=$VITE_API_URL
ENV VITE_REQUIRE_AUTH=$VITE_REQUIRE_AUTH
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s CMD wget -q -O- http://localhost/ >/dev/null || exit 1
