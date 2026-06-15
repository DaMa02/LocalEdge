# LocalEdge Frontend — Next.js multi-stage image
#
# NEXT_PUBLIC_* values are inlined into the client bundle AT BUILD TIME, so they
# must be supplied as build args (not just runtime env). Pass them with
# `--build-arg` or via docker-compose's `build.args`. These are public,
# browser-visible values by design — never put a server-side secret here.

# ---- deps: install node_modules from the lockfile ----
FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

# ---- build: compile the Next.js production bundle ----
FROM node:22-alpine AS build
WORKDIR /app

# Public, build-time configuration baked into the static client bundle.
ARG NEXT_PUBLIC_API_URL
ARG NEXT_PUBLIC_GOOGLE_MAPS_API_KEY
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    NEXT_PUBLIC_GOOGLE_MAPS_API_KEY=$NEXT_PUBLIC_GOOGLE_MAPS_API_KEY

COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

# ---- run: serve with `next start` ----
FROM node:22-alpine AS run
WORKDIR /app
ENV NODE_ENV=production

# Copy only what `next start` needs to run.
COPY --from=build /app/package.json /app/package-lock.json ./
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/.next ./.next
COPY --from=build /app/public ./public
COPY --from=build /app/next.config.ts ./next.config.ts

EXPOSE 3000

CMD ["npm", "run", "start"]
