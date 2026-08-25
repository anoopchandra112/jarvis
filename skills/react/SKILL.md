---
name: react
purpose: Modern React and Next.js frontend development, component architecture, hooks, and testing.
when_to_use:
  - react
  - frontend
  - next.js
  - vite
  - jsx
  - tsx
  - components
tools_required:
  - list_directory
  - read_file
  - write_file
  - edit_file
  - execute_command
constraints:
  - Use functional components with modern React hooks (useState, useEffect, useMemo, useCallback).
  - Adhere to existing project linting, TypeScript types, and styling patterns (Tailwind / CSS Modules).
  - Verify build using `npm run build` or `npm test`.
expected_output: Clean component code with typed props and passing build.
---

# React Development Skill

## Best Practices
1. Check `package.json` to verify React version (React 18 / 19) and bundler (Vite / Next.js / CRA).
2. Avoid unnecessary re-renders with proper dependency arrays in hooks.
3. Handle loading and error states cleanly in UI components.
4. Always run verification: `npm test` or `npm run build` after modifications.
