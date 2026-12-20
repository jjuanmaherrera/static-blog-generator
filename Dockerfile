FROM nginx:1.31.11-alpine-slim
COPY ./public /usr/share/nginx/html
