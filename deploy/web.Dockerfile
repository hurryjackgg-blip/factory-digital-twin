FROM node:20-alpine AS build
WORKDIR /workspace/apps/web
COPY apps/web/package*.json ./
RUN apk add --no-cache 7zip && npm ci
COPY apps/web ./
COPY models/continuous-factory-web /workspace/models/continuous-factory-web
COPY models/gltf/factory-v46.7z /workspace/models/gltf/factory-v46.7z
COPY models/gltf/safety-console /workspace/models/gltf/safety-console
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /workspace/apps/web/dist /usr/share/nginx/html
COPY deploy/nginx/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
