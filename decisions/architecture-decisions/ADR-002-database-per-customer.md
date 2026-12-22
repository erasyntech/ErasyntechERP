# ADR-002: Database per Customer

- Status: Accepted
- Decision Owner: Erasyntech
- Product: Erasyntech ERP
- Decision Type: SaaS Database Architecture

## 1. Context

Erasyntech ERP is a multi-tenant SaaS platform.

The platform will serve multiple companies,
organizations, educational institutions,
and other industries.

Customer data isolation, security, backup,
recovery, and independent database management
are critical requirements.

## 2. Decision

Adopt the Database per Customer architecture.

Each customer tenant will have a separate
PostgreSQL database.

A Central SaaS Control Database will manage
the overall SaaS platform.

## 3. Central SaaS Control Database

The central database will manage:

- Customer Registry
- Tenant Registry
- Subscription Management
- Module Entitlements
- Database Connection Registry
- Tenant Provisioning
- Tenant Status and Lifecycle
- Platform-level Configuration

## 4. Tenant Database

Each tenant database will contain that
customer's ERP business data.

Examples include:

- Accounting and Finance
- Employees and HR
- Inventory and Warehouse
- Sales and CRM
- Purchase and Procurement
- Manufacturing
- Industry-specific business data

The exact database structure will be defined
during detailed database design.

## 5. Security Requirements

- Tenant data must remain isolated.
- Tenant database access must be authorized
  by the server.
- Never trust client-provided tenant identifiers.
- Database credentials must never be exposed
  to frontend applications.
- Secrets must never be committed to Git.
- Database access must follow least-privilege principles.
- Tenant switching must require authorization.
- Cross-tenant access must be prevented and tested.

## 6. Operational Requirements

The architecture must eventually support:

- Automated tenant database provisioning
- Database migration management
- Independent backup and restoration
- Tenant database monitoring
- Connection pooling and connection limits
- Database lifecycle management
- Tenant deletion and retention policies

## 7. Consequences

### Positive

- Stronger customer data isolation.
- Independent tenant backup and recovery.
- Better control over tenant-specific operations.
- Easier customer-specific database management.
- Potential support for enterprise database requirements.

### Trade-offs

- More databases to manage.
- Increased provisioning complexity.
- Database connection management becomes important.
- Migration and backup automation are required.
- Infrastructure costs may increase with tenant count.

## 8. Future Technical Decisions

The following details remain open:

- PostgreSQL hosting topology
- Database server and cluster strategy
- Connection pooling strategy
- Tenant routing implementation
- Backup retention and recovery objectives
- Database migration orchestration
- High availability and disaster recovery

## 9. Final Decision

Database per Customer is approved
for Erasyntech ERP.

The Central SaaS Control Database will
coordinate tenant registration and management.

This decision may only be changed through
a documented and approved ADR revision.
