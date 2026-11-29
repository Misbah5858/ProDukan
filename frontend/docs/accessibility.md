# Accessibility Checks

Status: 2026-12-06. Owner/manager screens audited against axe-core 4.10.2.

## Fixes applied

- Every custom dialog closes on `Escape` (`src/lib/use-escape-to-close.ts`); the
  first field in product, adjustment, employee, and member dialogs receives focus.
- Dialogs expose `role="dialog"`, `aria-modal`, and `aria-labelledby`.
- Chart cards expose `role="img"` with a descriptive `aria-label`, so screen
  readers get a summary instead of an unlabeled SVG.
- Auth card titles are `h2` under the page `h1`; module pages have a visually
  hidden `h1`; `CardTitle` renders `h2`.
- Select placeholders and auth dividers meet 4.5:1 contrast.
- Label/input associations added on report date filters and Theme Studio color
  values. Scrollable audit/notification tables are keyboard-focusable regions.

## How to rerun

1. Start the frontend and sign in (owner for audit/team, manager for
   notifications/reports).
2. In Playwright MCP, run:

```js
await page.addScriptTag({
  url: "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js",
});
const results = await page.evaluate(() => axe.run(document));
return results.violations.map((v) => ({
  id: v.id,
  impact: v.impact,
  nodes: v.nodes.length,
}));
```

3. Repeat for `/login`, `/signup`, `/dashboard`, `/dashboard/inventory`,
   `/dashboard/sales`, `/dashboard/payroll`, `/dashboard/reports`,
   `/dashboard/settings`, `/dashboard/customization`, `/dashboard/team`,
   `/dashboard/notifications`, `/dashboard/audit`.
4. Open the adjustment dialog and run the same snippet there.

## Results

Zero violations on all pages above and on the stock adjustment dialog.
Keyboard: `Escape` closes each dialog; custom selects support arrow keys, Enter,
and Escape; tables are reachable in DOM order.
