# EasyPrint — Printing Shop SaaS Dashboard

A complete, professional frontend dashboard for college-area printing and photocopy shops.
Built with React, Vite, React Router DOM, Lucide React, and Recharts.

**All data is mock/simulated. No backend, no external APIs, no credentials required.**

---

## Quick Start

```bash
# Install dependencies
npm install

# Start development server
npm run dev
# → http://localhost:5173

# Build for production
npm run build

# Preview production build
npm run preview
```

---

## Tech Stack

| Tool            | Purpose                        |
|-----------------|-------------------------------|
| Vite            | Build tool & dev server        |
| React 18        | UI framework                   |
| React Router v6 | Client-side routing            |
| Lucide React    | Icon system                    |
| Recharts        | Charts & analytics             |
| localStorage    | Demo data persistence          |
| CSS Custom Props| Design system tokens           |

---

## Project Structure

```
src/
├── components/
│   ├── layout/
│   │   ├── Sidebar.jsx / Sidebar.css
│   │   ├── Topbar.jsx  / Topbar.css
│   │   └── DashboardLayout.jsx / DashboardLayout.css
│   └── common/
│       └── Toast.jsx / Toast.css
├── context/
│   └── AppContext.jsx          ← theme, sidebar, toasts, shop profile
├── pages/
│   ├── Overview.jsx            ← Stage 2
│   ├── Orders.jsx              ← Stage 3
│   ├── Customers.jsx           ← Stage 4
│   ├── Pricing.jsx             ← Stage 4
│   ├── Printers.jsx            ← Stage 5
│   ├── PrintJobs.jsx           ← Stage 5
│   ├── Analytics.jsx           ← Stage 6
│   └── Settings.jsx            ← Stage 6
├── data/                       ← mock data (Stage 2+)
├── services/                   ← service layer (Stage 2+)
├── utils/                      ← helpers (Stage 2+)
├── styles/
│   ├── variables.css           ← design tokens
│   ├── reset.css
│   ├── utilities.css
│   ├── components.css          ← shared component styles
│   └── index.css               ← entry
├── App.jsx
└── main.jsx
```

---

## Design System

Design tokens live in `src/styles/variables.css`.

- **Primary accent:** Indigo (`#4f46e5`)
- **Background:** Light grey (`#f4f6f9`)
- **Cards:** White with subtle shadow
- **Typography:** Inter, dark navy (`#0f172a`)
- **Dark mode:** Full `[data-theme="dark"]` override

Shared component classes: `.btn`, `.card`, `.badge`, `.input`, `.data-table`, `.icon-btn`, `.select`

---

## Features Completed (Stage 1)

- [x] Vite + React project scaffold
- [x] CSS design system (tokens, reset, utilities, components)
- [x] Collapsible sidebar with active nav, shop profile, mobile drawer
- [x] Topbar with search, notifications panel, theme toggle, profile dropdown
- [x] Dashboard layout shell with responsive margins
- [x] React Router v6 with all 8 routes
- [x] AppContext: theme, sidebar state, toast system, shop profile (localStorage)
- [x] Toast notification component (success / error / warning / info)
- [x] Responsive: desktop (1440px), tablet (1024px), mobile (390px)

---

## Roadmap

| Stage | Content                                      | Status      |
|-------|----------------------------------------------|-------------|
| 1     | Setup, shell, layout, routing                | ✅ Complete |
| 2     | Overview: KPIs, charts, activity, printers   | Pending     |
| 3     | Orders: full management, drawer, transitions | Pending     |
| 4     | Customers, Pricing, calculator               | Pending     |
| 5     | Printers, Print Jobs                         | Pending     |
| 6     | Analytics, Settings                          | Pending     |
| 7     | QA, polish, responsive review                | Pending     |

---

## Backend Migration Guide

React components call service functions — never raw data directly.

```js
// Example future swap: mock → FastAPI
// src/services/mockOrderService.js  →  src/services/orderService.js

orderService.getOrders()
orderService.getOrderById(id)
orderService.updateOrderStatus(id, status)
customerService.getCustomers()
pricingService.updatePricing(data)
```

Replace the service internals with `fetch`/`axios` calls to your FastAPI endpoints.
No UI components need to change.

---

## Demo Data

On first launch, demo data is seeded into `localStorage`.
Use **Settings → Reset Demo Data** (Stage 6) to restore defaults at any time.

> All printer connections, WhatsApp integrations, and print actions are **simulated**.
> No real hardware, messaging, or payment systems are connected.
