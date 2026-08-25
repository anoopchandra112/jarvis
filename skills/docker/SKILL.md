---
name: docker
purpose: Dockerfile and Docker Compose containerization, multi-stage builds, and environment orchestration.
when_to_use:
  - docker
  - compose
  - container
  - dockerfile
  - deployment
tools_required:
  - docker_ps
  - docker_build
  - docker_compose_config
  - read_file
  - write_file
constraints:
  - Use multi-stage builds to minimize image footprint.
  - Never bake credentials or private tokens into Docker images.
  - Validate syntax using `docker compose config`.
expected_output: Validated Dockerfile or docker-compose.yml files.
---

# Docker Development Skill

## Best Practices
1. Pin base image versions (e.g., `python:3.12-slim` instead of `latest`).
2. Order Dockerfile layers from least frequently changed to most frequently changed to optimize layer caching.
3. Verify configuration with `docker compose config`.
