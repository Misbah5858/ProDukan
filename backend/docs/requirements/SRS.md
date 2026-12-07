<div align="center">

# The Islamia University of Bahawalpur

## Department of Computer Science

![alt text](image.png)

# SOFTWARE REQUIREMENTS SPECIFICATION

## (SRS DOCUMENT)

## For:

## ProDukan:

## Inventory, Staff, & Growth in One Place.

## By:

## Misbah Ishaq

## F22BDOCS1M01051

## 7th Semester (2M)

## Session Spring 2023 - 2027

## Supervisor:

## Dr. Waqas Sharif

## Bachelor of Science in Computer Science

</div>
<div style="page-break-after: always;"></div>

---

### Revision History

The following table records all official revisions made to this document to ensure version control and traceability.

| Version | Date          | Author       | Description                               |
| :------ | :------------ | :----------- | :---------------------------------------- |
| **1.0** | 26 April 2026 | Misbah Ishaq | Initial ProDukan SRS draft.               |
| **1.1** | 28 April 2026 | Misbah Ishaq | Rebuilt format and diagrams for ProDukan. |

<br>

### Document Approval

This section documents the formal review and evaluation records by supervisors and academic stakeholders.

| Reviewer             | Date          | Version | Comments / Feedback |
| :------------------- | :------------ | :------ | :------------------ |
| **Dr. Waqas Sharif** | 28 April 2026 | 1.1     | Pending review.     |

<br>

## Table of Contents

- [1. Introduction](#1-introduction)
  - [1.1 Purpose](#11-purpose)
  - [1.2 Scope](#12-scope)
  - [1.3 Definitions, Acronyms, and Abbreviations](#13-definitions-acronyms-and-abbreviations)
  - [1.4 References](#14-references)
  - [1.5 Overview](#15-overview)
- [2. The Overall Description](#2-the-overall-description)
  - [2.1 Product Perspective](#21-product-perspective)
    - [2.1.1 Operations](#211-operations)
    - [2.1.2 Site Adaptation Requirements](#212-site-adaptation-requirements)
  - [2.2 Product Functions](#22-product-functions)
  - [2.3 User Characteristics](#23-user-characteristics)
  - [2.4 General Constraints](#24-general-constraints)
  - [2.5 Assumptions and Dependencies](#25-assumptions-and-dependencies)
- [3. Specific Requirements](#3-specific-requirements)
  - [3.1 External Interface Requirements](#31-external-interface-requirements)
    - [3.1.1 System Interfaces](#311-system-interfaces)
    - [3.1.2 Interfaces](#312-interfaces)
    - [3.1.3 Hardware Interfaces](#313-hardware-interfaces)
    - [3.1.4 Software Interfaces](#314-software-interfaces)
      - [3.1.4.1 PostgreSQL 16](#3141-postgresql-16)
      - [3.1.4.2 Resend](#3142-resend)
    - [3.1.5 Communications Interfaces](#315-communications-interfaces)
  - [3.2 Functional Requirements](#32-functional-requirements)
    - [3.2.1 Authentication and Access](#321-authentication-and-access)
    - [3.2.2 Tenant and Shop Management](#322-tenant-and-shop-management)
    - [3.2.3 Inventory and Stock Management](#323-inventory-and-stock-management)
    - [3.2.4 Sales Order Management](#324-sales-order-management)
    - [3.2.5 Payroll Management](#325-payroll-management)
    - [3.2.6 Reports and Analytics](#326-reports-and-analytics)
    - [3.2.7 Audit and Notifications](#327-audit-and-notifications)
  - [3.3 Use Cases](#33-use-cases)
    - [3.3.1 Use Case 1: Add and Manage Inventory](#331-use-case-1-add-and-manage-inventory)
    - [3.3.2 Use Case 2: Create Sales Order](#332-use-case-2-create-sales-order)
    - [3.3.3 Use Case 3: Process Payroll](#333-use-case-3-process-payroll)
    - [3.3.4 Use Case 4: Review Reports](#334-use-case-4-review-reports)
    - [3.3.5 Use Case 5: Manage Roles and Shop Access](#335-use-case-5-manage-roles-and-shop-access)
  - [3.4 Classes / Objects](#34-classes--objects)
    - [3.4.1 User](#341-user)
    - [3.4.2 Shop](#342-shop)
    - [3.4.3 RoleAssignment](#343-roleassignment)
    - [3.4.4 Product](#344-product)
    - [3.4.5 StockEntry](#345-stockentry)
    - [3.4.6 SalesOrder](#346-salesorder)
    - [3.4.7 SalesOrderItem](#347-salesorderitem)
    - [3.4.8 Employee](#348-employee)
    - [3.4.9 PayrollRecord](#349-payrollrecord)
    - [3.4.10 ReportRequest](#3410-reportrequest)
    - [3.4.11 AuditEvent](#3411-auditevent)
    - [3.4.12 Notification](#3412-notification)
  - [3.5 Non-Functional Requirements](#35-non-functional-requirements)
    - [3.5.1 Performance](#351-performance)
    - [3.5.2 Reliability](#352-reliability)
    - [3.5.3 Availability](#353-availability)
    - [3.5.4 Security](#354-security)
    - [3.5.5 Maintainability](#355-maintainability)
    - [3.5.6 Portability](#356-portability)
  - [3.6 Inverse Requirements](#36-inverse-requirements)
  - [3.7 Logical Database Requirements](#37-logical-database-requirements)
  - [3.8 Design Constraints](#38-design-constraints)
    - [3.8.1 Standards Compliance](#381-standards-compliance)

---

# 1. Introduction

This SRS defines the required behavior of ProDukan. It is written for academic reviewers, the project supervisor, developers, testers, and maintainers. It states externally visible behavior, constraints, and measurable quality requirements without prescribing implementation details or design.

## 1.1 Purpose

The purpose of this SRS is to define functional and non-functional requirements for ProDukan, a multi-tenant retail management platform for small and medium shops. The intended audience includes the project supervisor, developers, QA engineers, UI/UX designers, DevOps, and security reviewers.

## 1.2 Scope

ProDukan is a web-based SaaS platform that enables shops to manage inventory, sales, payroll, and reporting from a single system.

ProDukan will:

- Support secure authentication and role-based access.
- Manage product catalog, stock levels, sales orders, and payroll records.
- Provide analytics and reports for operational and finance insights.
- Enforce multi-tenant isolation so each shop can access only its own data.
- Record audit events for auth, payroll adjustments, and stock mutations.

ProDukan will not:

- Provide a native mobile application in the current phase.
- Replace full ERP systems for manufacturing or supply-chain planning.
- Support offline-first operation in the current release.

## 1.3 Definitions, Acronyms, and Abbreviations

| Term  | Meaning                                                  |
| ----- | -------------------------------------------------------- |
| API   | Application Programming Interface                        |
| CRUD  | Create, Read, Update, Delete                             |
| JWT   | JSON Web Token                                           |
| KPI   | Key Performance Indicator                                |
| NFR   | Non-Functional Requirement                               |
| POS   | Point of Sale                                            |
| RBAC  | Role-Based Access Control                                |
| REST  | Representational State Transfer                          |
| SaaS  | Software as a Service                                    |
| SRS   | Software Requirements Specification                      |
| SQL   | Structured Query Language                                |
| UI    | User Interface                                           |
| Paisa | Smallest currency unit used for money stored as integers |

## 1.4 References

| Reference                | Description                                  |
| ------------------------ | -------------------------------------------- |
| IEEE 830-1998            | Software Requirements Specification guidance |
| Django Documentation     | Backend framework reference                  |
| Next.js Documentation    | Frontend framework reference                 |
| Django ORM Documentation | ORM and data access patterns                 |
| PostgreSQL Documentation | Relational database reference                |
| Resend Documentation     | Email delivery reference                     |
| OWASP Top 10             | Application security risk and control guide  |

## 1.5 Overview

This SRS has three sections: Section 1 (context and references), Section 2 (overall system description), and Section 3 (formal requirements for implementation and testing).

---

# 2. The Overall Description

This section provides background and constraints that shape the detailed requirements in Section 3. It describes the system in terms understandable to stakeholders.

## 2.1 Product Perspective

ProDukan is a standalone web-based information system with authenticated workflows for inventory, sales, payroll, and reporting. The system is treated as a black box that exchanges data with clients and external services.

```mermaid
flowchart LR
    %% Style Definitions for Transparent BG and Black Text
    classDef actor fill:none,stroke:#000,stroke-width:2px,color:#000;
    classDef app fill:none,stroke:#000,stroke-width:1.5px,color:#000;
    classDef db fill:none,stroke:#000,stroke-width:2px,color:#000;
    classDef ext fill:none,stroke:#000,stroke-width:1px,stroke-dasharray: 5 5,color:#000;

    %% Nodes
    Owner(["Shop Owner"])
    Staff(["Staff/Manager"])

    subgraph System["ProDukan Core"]
        UI["Next.js Dashboard <br/> (Management UI)"]
        API["Django Backend <br/> (Business Logic)"]
    end

    DB[(PostgreSQL <br/> Tenant Data)]
    Email["Resend API <br/> (Alerts)"]

    %% Connections
    Owner & Staff ==> UI
    UI <==> API
    API <==> DB
    API ==> Email

    %% Apply Classes
    class Owner,Staff actor;
    class UI,API app;
    class DB db;
    class Email ext;

    %% Transparency and Black Text for Subgraph
    style System fill:none,stroke:#000,color:#000
```

ProDukan centralizes retail operations, analytics, and audit workflows. External systems provide durable storage and email delivery.

### 2.1.1 Operations

ProDukan supports interactive and background operations.

- Interactive: login, product management, stock updates, order creation, payroll processing, and report views.
- Background: token lifecycle handling, scheduled report aggregation, audit event persistence, email delivery.
- Administrative: role assignment, tenant setup, module-level access control.

### 2.1.2 Site Adaptation Requirements

ProDukan requires environment-specific initialization before activation.

- A PostgreSQL database connection must be configured and schema migrations applied before system activation.
- JWT secrets and security settings must be configured via environment variables.
- Resend API key and sender identity must be configured for email workflows.
- The frontend API base URL must point to the deployed backend `/api/v1` endpoints.
- Rate limiting, CORS, and allowed host settings must match the deployment domain.
- Logging and monitoring destinations must be configured for operational tracking.

## 2.2 Product Functions

The system shall support the following major functions.

1. User registration, login, logout, and JWT refresh with role-aware access.
2. Tenant-scoped inventory management for products and stock adjustments.
3. Sales order lifecycle management with totals and stock deduction.
4. Payroll processing for employees with period tracking and history.
5. Reporting and analytics for operational and financial KPIs.
6. Audit logging for auth, payroll, and stock mutations.

Functions are grouped by user journey: access, operations, insight, and governance.

## 2.3 User Characteristics

ProDukan serves four primary user groups.

- Owners: make business-level decisions and require full visibility.
- Managers: handle day-to-day inventory, sales, and payroll operations.
- Staff: perform limited operational actions based on assigned roles.
- Supervisors/Reviewers: require traceable and predictable system behavior.

## 2.4 General Constraints

The following items limit the developer's options.

- The system uses Django on the backend and Next.js on the frontend.
- Authentication relies on JWT; no other authentication providers are currently required.
- Production relational data must be stored in PostgreSQL.
- Multi-tenant isolation is mandatory and enforced via `shop_id`.
- Monetary values must be stored and processed as integer paisa, never float.
- API routes shall remain versioned under `/api/v1`.
- Security and audit flows must satisfy least-privilege access controls.

## 2.5 Assumptions and Dependencies

The requirements stated in this SRS assume the following conditions. Changes to any of these would require corresponding changes to the SRS.

- Users have internet access and a modern web browser.
- PostgreSQL remains available during normal operation.
- Resend API credentials remain valid and active.
- PostgreSQL schema migrations are applied before production release.
- Frontend and backend are deployed with compatible environment variables and base URLs.

---

# 3. Specific Requirements

This section defines detailed requirements used for design, implementation, and testing. Requirements in this section are correct, unambiguous, verifiable, and uniquely identifiable.

---

## 3.1 External Interface Requirements

### 3.1.1 System Interfaces

ProDukan shall interface with the following external systems.

| External System | Purpose                    | Interface Requirement                                               |
| --------------- | -------------------------- | ------------------------------------------------------------------- |
| PostgreSQL      | Primary relational storage | Persist tenant-scoped users, products, orders, payroll, and reports |
| Resend          | Email delivery             | Send verification and notification emails                           |
| Browser         | Client runtime             | Render the web application and handle user actions                  |

### 3.1.2 Interfaces

The user interface shall be a responsive web GUI.

- The system shall present authenticated dashboards for inventory, sales, payroll, and reports.
- The system shall provide accessible controls supporting keyboard navigation and screen reader use.
- The system shall provide clear loading, empty, success, and error states for all asynchronous actions.
- The system shall support desktop and mobile viewport layouts.

### 3.1.3 Hardware Interfaces

The system has no direct hardware interface requirements.

### 3.1.4 Software Interfaces

ProDukan interfaces with required external software and services. Interfaces are HTTPS with JSON unless noted.

| Software        | Name                                   | Purpose                             | Required Behavior                                  |
| --------------- | -------------------------------------- | ----------------------------------- | -------------------------------------------------- |
| Backend API     | ProDukan REST API                      | Serves application data and actions | JSON request and response exchange over HTTPS      |
| Browser         | Modern web browser                     | Client runtime                      | Render the web application and handle user actions |
| Database        | PostgreSQL 16 (dev), PostgreSQL (prod) | Persistent storage                  | Provide durable transactional storage              |
| Email service   | Resend                                 | Message delivery                    | Send transactional email notifications             |
| Migration layer | Django Migrations                      | Schema control                      | Versioned schema upgrades and rollback support     |

#### 3.1.4.1 PostgreSQL 16

Purpose: Primary relational store for users, shops, inventory, sales, payroll, and reports.

Interface definition: SQL over the PostgreSQL wire protocol via Django ORM. Message content includes SQL statements, parameters, and transaction boundaries; responses return rowsets and status codes. Development uses a postgres:16 container; production must be compatible with PostgreSQL.

#### 3.1.4.2 Resend

Purpose: Transactional email delivery for verification and system notifications.

Interface definition: HTTPS JSON requests with sender, recipient, subject, and html or text content. Responses return message id and delivery status.

### 3.1.5 Communications Interfaces

The system shall use HTTPS for all network communications.

- HTTPS with TLS 1.2+ shall be used for API and external service calls.
- API payloads shall be exchanged as JSON unless multipart upload is required.
- Authentication tokens shall be transmitted using secure headers or cookies per deployment policy.
- Health checks shall be available at `/health/live` and `/health/ready`.

---

## 3.2 Functional Requirements

This section describes specific features of the ProDukan platform.

### 3.2.1 Authentication and Access

#### 3.2.1.1 Introduction

ProDukan shall support registration, login, logout, JWT refresh, and role-based authorization with secure error responses.

#### 3.2.1.2 Inputs

- Registration data: name, email, password, and role selection.
- Login credentials.
- Refresh token.

#### 3.2.1.3 Processing

- Validate input formats and enforce password policy.
- Enforce unique email constraint and create a user record.
- Issue and rotate JWT access and refresh tokens.
- Enforce role checks for protected routes using server-side authorization.

#### 3.2.1.4 Outputs

- Created account record and authentication tokens.
- Logout acknowledgment and token invalidation response.

#### 3.2.1.5 Error Handling

- Reject duplicate emails, invalid credentials, or expired tokens.
- Block login for disabled accounts.
- Return rate-limit responses on excessive attempts.

### 3.2.2 Tenant and Shop Management

#### 3.2.2.1 Introduction

ProDukan shall allow creation of shops, assignment of users to shops, and role-based access enforcement per tenant.

#### 3.2.2.2 Inputs

- Shop profile data (name, address, contact).
- User role assignments and membership changes.

#### 3.2.2.3 Processing

- Create shop records and bind owner role to the creating user.
- Enforce unique shop identifiers where required.
- Apply `shop_id` scoping on all tenant-owned reads and writes.

#### 3.2.2.4 Outputs

- Created or updated shop record.
- Role assignment confirmations.

#### 3.2.2.5 Error Handling

- Reject unauthorized role changes.
- Reject invalid or duplicate shop metadata.

### 3.2.3 Inventory and Stock Management

#### 3.2.3.1 Introduction

ProDukan shall support product management and stock adjustments within a tenant scope.

#### 3.2.3.2 Inputs

- Product metadata: name, SKU, unit price, status.
- Stock adjustment requests: quantity delta, reason, reference.

#### 3.2.3.3 Processing

- Validate product attributes and SKU uniqueness per shop.
- Store product records and initial stock levels.
- Record stock adjustments and prevent negative stock when configured.
- Emit audit events for stock mutations.

#### 3.2.3.4 Outputs

- Product record with current stock level.
- Stock adjustment acknowledgment.

#### 3.2.3.5 Error Handling

- Reject invalid pricing or malformed SKUs.
- Reject adjustments that violate stock constraints.

### 3.2.4 Sales Order Management

#### 3.2.4.1 Introduction

ProDukan shall support creation and tracking of sales orders with stock deduction and totals computed in paisa.

#### 3.2.4.2 Inputs

- Order header: customer reference, payment method, status.
- Line items: product id, quantity, unit price.

#### 3.2.4.3 Processing

- Validate item availability and pricing.
- Compute line totals and order totals using integer paisa.
- Persist orders and items in a transaction.
- Deduct stock quantities and record audit events.

#### 3.2.4.4 Outputs

- Sales order record with totals and status.
- Updated stock levels.

#### 3.2.4.5 Error Handling

- Reject orders with insufficient stock or invalid products.
- Reject inconsistent totals or malformed payloads.

### 3.2.5 Payroll Management

#### 3.2.5.1 Introduction

ProDukan shall support payroll record creation and history retrieval for each shop.

#### 3.2.5.2 Inputs

- Employee data: name, role, base compensation.
- Payroll period, allowances, deductions.

#### 3.2.5.3 Processing

- Validate payroll period uniqueness per employee.
- Compute gross and net pay using integer paisa.
- Persist payroll records and audit payroll adjustments.

#### 3.2.5.4 Outputs

- Created payroll record and summary.
- Payroll history list per employee.

#### 3.2.5.5 Error Handling

- Reject invalid periods or duplicate payroll entries.
- Reject unauthorized payroll edits.

### 3.2.6 Reports and Analytics

#### 3.2.6.1 Introduction

ProDukan shall provide filtered reports and KPI summaries for inventory, sales, and payroll.

#### 3.2.6.2 Inputs

- Date range filters and module selections.
- Authenticated user context.

#### 3.2.6.3 Processing

- Aggregate totals and counts scoped by `shop_id`.
- Compute KPI trends and summaries for the selected period.

#### 3.2.6.4 Outputs

- Report datasets and KPI summaries.
- Export-ready outputs where supported.

#### 3.2.6.5 Error Handling

- Reject invalid date ranges or unauthorized access.

### 3.2.7 Audit and Notifications

#### 3.2.7.1 Introduction

ProDukan shall record audit events for sensitive actions and deliver notifications for key system events.

#### 3.2.7.2 Inputs

- Audit event triggers (auth, payroll adjustments, stock mutations).
- Email notification triggers and templates.

#### 3.2.7.3 Processing

- Persist immutable audit events with actor, entity, and timestamp metadata.
- Send email notifications through Resend where configured.
- Deduplicate or throttle repeated notifications where applicable.

#### 3.2.7.4 Outputs

- Audit log entries.
- Notification delivery status records.

#### 3.2.7.5 Error Handling

- Return graceful errors when email delivery fails.
- Prevent audit loss on transient failures by retry or queue policy.

---

## 3.3 Use Cases

This section contains use cases of the ProDukan system.

<p align="center">
  <img src="../produkan.png" alt="Use Case Diagram">
</p>

### 3.3.1 Use Case 1: Add and Manage Inventory

| Field       | Value                                                                                                                                                             |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ID          | UC-01                                                                                                                                                             |
| Name        | Add and Manage Inventory                                                                                                                                          |
| Description | Owner or manager adds products and updates stock levels.                                                                                                          |
| Actors      | Owner, Manager                                                                                                                                                    |
| Main Flow   | 1. User opens inventory module.<br>2. User creates or edits a product.<br>3. User records stock adjustment.<br>4. System updates inventory list and stock totals. |
| Alt Flow    | 1. Staff updates stock with limited permissions.                                                                                                                  |
| Exception   | N/A                                                                                                                                                               |

Postconditions: Inventory records and stock levels are updated and auditable.

### 3.3.2 Use Case 2: Create Sales Order

| Field       | Value                                                                                                                                                              |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| ID          | UC-02                                                                                                                                                              |
| Name        | Create Sales Order                                                                                                                                                 |
| Description | Staff or manager records a sale and updates stock.                                                                                                                 |
| Actors      | Staff, Manager                                                                                                                                                     |
| Main Flow   | 1. User selects products and quantities.<br>2. System validates stock and computes totals.<br>3. User confirms order.<br>4. System stores order and deducts stock. |
| Alt Flow    | 1. System rejects order if stock is insufficient.                                                                                                                  |
| Exception   | N/A                                                                                                                                                                |

Postconditions: Sales order is stored and stock quantities are updated.

```mermaid
%%{init: { "theme": "base", "themeVariables": { "background":"transparent", "mainBkg":"transparent", "actorBkg":"transparent", "nodeBkg":"transparent", "lineColor":"#000", "textColor":"#000", "actorBorder":"#000", "actorTextColor":"#000", "signalColor":"#000", "signalTextColor":"#000", "labelBoxBkgColor":"transparent", "labelBoxBorderColor":"#000", "loopTextColor":"#000", "noteBkgColor":"transparent", "noteBorderColor":"#000", "noteTextColor":"#000" } } }%%
sequenceDiagram
    actor Staff
    participant UI as Web Client
    participant API as ProDukan API
    participant DB as PostgreSQL

    Staff->>UI: Create order
    UI->>API: POST /sales/orders
    API->>DB: Insert order + items
    API->>DB: Update stock
    DB-->>API: Commit
    API-->>UI: Order confirmation
```

### 3.3.3 Use Case 3: Process Payroll

| Field       | Value                                                                                                                                                                               |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ID          | UC-03                                                                                                                                                                               |
| Name        | Process Payroll                                                                                                                                                                     |
| Description | Owner or manager creates payroll record for an employee and period.                                                                                                                 |
| Actors      | Owner, Manager                                                                                                                                                                      |
| Main Flow   | 1. User selects employee and payroll period.<br>2. User enters earnings and deductions.<br>3. System validates uniqueness and computes net pay.<br>4. System stores payroll record. |
| Alt Flow    | 1. System rejects duplicate payroll period.                                                                                                                                         |
| Exception   | N/A                                                                                                                                                                                 |

Postconditions: Payroll record is stored and available in history.

### 3.3.4 Use Case 4: Review Reports

| Field       | Value                                                                                                                                                                    |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| ID          | UC-04                                                                                                                                                                    |
| Name        | Review Reports                                                                                                                                                           |
| Description | Owner or manager reviews KPI summaries and operational reports.                                                                                                          |
| Actors      | Owner, Manager                                                                                                                                                           |
| Main Flow   | 1. User opens reports module.<br>2. User applies date and module filters.<br>3. System returns KPI summaries and charts.<br>4. User exports or shares results if needed. |
| Alt Flow    | 1. User changes filter range and refreshes results.                                                                                                                      |
| Exception   | N/A                                                                                                                                                                      |

Postconditions: Report data is displayed and optionally exported.

### 3.3.5 Use Case 5: Manage Roles and Shop Access

| Field       | Value                                                                                                                                                                   |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ID          | UC-05                                                                                                                                                                   |
| Name        | Manage Roles and Shop Access                                                                                                                                            |
| Description | Owner assigns or revokes roles for shop members.                                                                                                                        |
| Actors      | Owner                                                                                                                                                                   |
| Main Flow   | 1. Owner opens access management.<br>2. Owner assigns role to a user.<br>3. System validates permissions and updates role assignment.<br>4. System records audit event. |
| Alt Flow    | 1. Owner revokes role access for a user.                                                                                                                                |
| Exception   | N/A                                                                                                                                                                     |

Postconditions: Role assignments are updated and audited.

---

## 3.4 Classes / Objects

This section contains major classes of the ProDukan system.

```mermaid
classDiagram
  class Shop {
    +id
    +name
    +slug
    +tenant_db_name
  }
  class User {
    +id
    +shop_id
    +full_name
    +email
    +password_hash
    +role
    +is_active
  }
  class RoleAssignment {
    +user_id
    +shop_id
    +role
  }
  class Product {
    +id
    +shop_id
    +name
    +sku-Stock Keeping Unit
    +category
    +unit_price_paisa
    +stock_quantity
    +reorder_level
    +is_active
  }
  class StockEntry {
    +id
    +product_id
    +quantity_delta
  }
  class SalesOrder {
    +id
    +shop_id
    +order_code
    +customer_name
    +status
    +payment_method
    +total_amount_paisa
  }
  class SalesOrderItem {
    +order_id
    +product_id
    +quantity
  }
  class Employee {
    +id
    +name
  }

  Shop "1" --> "*" User
  User "1" --> "*" RoleAssignment
  Shop "1" --> "*" RoleAssignment
  Shop "1" --> "*" Product
  Product "1" --> "*" StockEntry
  Shop "1" --> "*" SalesOrder
  SalesOrder "1" --> "*" SalesOrderItem
  Shop "1" --> "*" Employee
```

### 3.4.1 User

#### 3.4.1.1 Attributes

- id, email, password_hash, role, shop_id, is_active.

#### 3.4.1.2 Functions

- Register, authenticate, role-check.

Reference: 3.2.1, 3.2.2.

### 3.4.2 Shop

#### 3.4.2.1 Attributes

- id, name, address, contact_email, created_at.

#### 3.4.2.2 Functions

- Create, update, bind users to tenant.

Reference: 3.2.2.

### 3.4.3 RoleAssignment

#### 3.4.3.1 Attributes

- user_id, shop_id, role, assigned_by, assigned_at.

#### 3.4.3.2 Functions

- Grant or revoke role access per shop.

Reference: 3.2.2.

### 3.4.4 Product

#### 3.4.4.1 Attributes

- id, shop_id, name, sku, unit_price_paisa, is_active.

#### 3.4.4.2 Functions

- Create, update, list, and deactivate products.

Reference: 3.2.3.

### 3.4.5 StockEntry

#### 3.4.5.1 Attributes

- id, shop_id, product_id, quantity_delta, reason, created_by, created_at.

#### 3.4.5.2 Functions

- Adjust stock and record audit metadata.

Reference: 3.2.3, 3.2.7.

### 3.4.6 SalesOrder

#### 3.4.6.1 Attributes

- id, shop_id, status, total_paisa, created_at, created_by.

#### 3.4.6.2 Functions

- Create orders, update status, summarize totals.

Reference: 3.2.4.

### 3.4.7 SalesOrderItem

#### 3.4.7.1 Attributes

- order_id, product_id, quantity, unit_price_paisa, line_total_paisa.

#### 3.4.7.2 Functions

- Compute item totals and validate quantities.

Reference: 3.2.4.

### 3.4.8 Employee

#### 3.4.8.1 Attributes

- id, shop_id, name, role_title, is_active.

#### 3.4.8.2 Functions

- Maintain employee records and status.

Reference: 3.2.5.

### 3.4.9 PayrollRecord

#### 3.4.9.1 Attributes

- id, shop_id, employee_id, period_start, period_end, gross_paisa, net_paisa.

#### 3.4.9.2 Functions

- Create payroll records and enforce period uniqueness.

Reference: 3.2.5, 3.2.7.

### 3.4.10 ReportRequest

#### 3.4.10.1 Attributes

- id, shop_id, filters, created_by, created_at.

#### 3.4.10.2 Functions

- Generate filtered report responses.

Reference: 3.2.6.

### 3.4.11 AuditEvent

#### 3.4.11.1 Attributes

- id, shop_id, actor_id, event_type, entity_type, entity_id, created_at, metadata.

#### 3.4.11.2 Functions

- Append immutable audit events for sensitive actions.

Reference: 3.2.7.

### 3.4.12 Notification

#### 3.4.12.1 Attributes

- id, recipient_id, channel, subject, status, created_at.

#### 3.4.12.2 Functions

- Send and record notification delivery.

Reference: 3.2.7.

---

## 3.5 Non-Functional Requirements

### 3.5.1 Performance

- 3.5.1.1: Standard read endpoints should achieve p95 response time below 200 ms under normal local benchmark profile.
- 3.5.1.2: List endpoints shall use pagination and enforce explicit upper bounds.
- 3.5.1.3: High-frequency filters (`shop_id`, `created_at`, status fields) shall be indexed.

### 3.5.2 Reliability

- 3.5.2.1: Database writes shall use transactions for multi-step mutations.
- 3.5.2.2: Failures shall return safe error payloads without internal stack traces.
- 3.5.2.3: Migrations shall support deterministic forward application and controlled rollback.

### 3.5.3 Availability

- 3.5.3.1: Health probes shall expose live and ready status endpoints.
- 3.5.3.2: Non-critical integration failure shall not crash core modules.
- 3.5.3.3: Authenticated workflows shall degrade gracefully if email delivery is unavailable.

### 3.5.4 Security

- 3.5.4.1: All protected endpoints shall require valid JWT authentication.
- 3.5.4.2: Authorization shall be server-side and role-aware by default deny.
- 3.5.4.3: Input payloads shall be validated and sanitized before persistence.
- 3.5.4.4: Tenant boundary checks using `shop_id` shall be mandatory for all tenant-owned data access.
- 3.5.4.5: Secrets shall never be hardcoded in source, tests, or logs.

### 3.5.5 Maintainability

- 3.5.5.1: Backend code shall follow layered design (routers, schemas, services, repositories, models).
- 3.5.5.2: API contracts shall remain versioned under `/api/v1`.
- 3.5.5.3: Modules should stay focused and avoid unnecessary cross-module coupling.

### 3.5.6 Portability

- 3.5.6.1: Platform shall run on modern Chromium, Firefox, and Safari browsers.
- 3.5.6.2: Deployment shall remain environment-variable driven for local, staging, and production profiles.

---

## 3.6 Inverse Requirements

The system shall not:

- Allow cross-tenant reads or writes without matching `shop_id`.
- Store money values as float in business logic or persistent storage.
- Expose debug stack traces to API clients.
- Bypass authentication or role checks for protected operations.
- Permit destructive schema changes outside migration workflow.
- Commit secrets, API keys, or passwords to repository.

---

## 3.7 Logical Database Requirements

ProDukan data shall be organized around normalized domain entities and their relationships.

- Core entities: users, shops, products, stock entries, sales orders, payroll records, and reports.
- Every tenant-owned table shall include `shop_id` foreign key or equivalent scope attribute.
- Money fields shall use integer columns storing paisa values.
- Status-driven records shall use constrained enum or text states.
- Referential integrity shall be enforced with foreign keys.
- Audit events shall preserve time-stamped activity history for auth, payroll, and stock updates.

Logical database rules:

- Unique constraints shall protect email and per-shop SKU uniqueness.
- Only one role assignment shall exist per user per shop per role.
- Payroll records shall be unique per employee and period.
- Sales orders shall not reference inactive products.
- Audit events shall be append-only and immutable.

---

## 3.8 Design Constraints

ProDukan shall operate within the following constraints.

- Backend stack shall remain Django with Django REST Framework and Django ORM.
- Frontend stack shall remain Next.js with TypeScript and Tailwind CSS.
- PostgreSQL shall remain the authoritative relational data store.
- Resend shall remain the transactional email service.
- API routes shall remain prefixed with `/api/v1`.
- Authentication shall remain token-based using JWT.
- Multi-tenant isolation and role-based authorization shall remain mandatory.

### 3.8.1 Standards Compliance

The system shall comply with the following standards and practices where applicable.

- IEEE 830-1998 style requirements documentation.
- REST API design with clear resource naming and correct HTTP method use.
- OWASP Top 10 and least-privilege authorization principles.
- Accessibility practices for keyboard navigation, semantic structure, and readable contrast.
- PEP 8 for Python backend code style.
- TypeScript strict mode and maintainable React component patterns for frontend code.

---

_End of Document_
