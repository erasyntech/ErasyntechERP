# Erasyntech ERP - AI Development Guidelines

## 1. Project Identity

Project Name: Erasyntech ERP
Product Type: Modular Multi-Tenant SaaS ERP
Product Owner: Erasyntech

This is a long-term commercial SaaS product.

It must support companies, businesses, organizations,
educational institutions, and multiple industries.

## 2. Primary Objective

Build a reusable ERP platform consisting of:

1. Common Core ERP
2. Industry-specific modules
3. Customer-specific custom modules
4. Central SaaS management platform

Do not design the product for only one company.

## 3. Technology Stack

- ERP Framework: Tryton
- Backend Language: Python
- Database: PostgreSQL
- Knowledge Graph: Graphify
- Editor: Visual Studio Code
- AI Coding Agent: OpenCode
- Version Control: Git

Do not introduce another major framework or database
without documenting the reason and obtaining approval.

## 4. SaaS Architecture Principles

### Customer Onboarding

Use the approved Hybrid Onboarding Model.

Customers select an industry, receive an appropriate
ERP package, and enable additional modules.

Customer-specific customization must remain modular.

### Tenant Database

Approved decision: Database per Customer.

Each tenant must have a separate database.

A central SaaS Control Database will manage:

- Customer Registry
- Tenant Registry
- Subscription Management
- Module Entitlements
- Database Connection Registry
- Tenant Provisioning

Never expose one tenant's data to another tenant.

Never trust a client-provided tenant identifier
without server-side authorization.

Database credentials must never be committed to Git.

### Application Server

Application deployment architecture is not finalized.

Do not assume shared, dedicated, or hybrid deployment
has been approved until an Architecture Decision Record
is accepted.

## 5. ERP Module Principles

Use modular and reusable architecture.

Separate:

- Core business functionality
- Industry-specific functionality
- Customer-specific customizations
- SaaS platform management

Avoid duplicating existing business logic.

Before creating a custom module, inspect existing
Tryton functionality and available modules.

## 6. Industry Coverage

Initial target industries:

- Manufacturing
- Education
- Retail and Trading
- NGO and Non-profit
- Healthcare
- Services
- General Business

Do not assume all industries have identical workflows.

## 7. Internationalization and Localization

Plan for:

- Multiple currencies
- Multiple languages
- Time zones
- Regional tax systems
- Configurable accounting rules
- Bangladesh-specific requirements
- International market requirements

Do not hardcode regional tax or compliance rules.

Validate legal and regulatory requirements before
implementing them.

## 8. Graphify Guidelines

Graphify is the project's Knowledge Graph tool.

Use it to analyze:

- Source code dependencies
- Module relationships
- Database relationships
- Architecture components
- Documentation dependencies

Generated graph data must be reviewed.

Do not treat generated relationships as verified
business requirements.

Keep Graphify-generated outputs organized
inside graphify-out/.

## 9. Development Rules

- Read existing documentation before making changes.
- Inspect existing code before modifying it.
- Prefer small, testable changes.
- Write automated tests for important functionality.
- Avoid unnecessary dependencies.
- Follow official Tryton conventions.
- Document architectural decisions.
- Never invent configuration values.
- Never expose secrets or credentials.

## 10. Storage Policy

The primary project directory is:

D:\Erasyntech-ERP

WSL path:

/mnt/d/Erasyntech-ERP

Keep project source code, documentation,
virtual environments, and generated project data
on the D: drive whenever practical.

Do not intentionally place large project dependencies
on the C: drive.

## 11. AI Agent Restrictions

AI agents must not:

- Change approved architecture without approval.
- Delete important files without permission.
- Commit secrets or environment files.
- Modify production databases without approval.
- Install major dependencies without explaining
  their purpose and storage location.
- Start large implementation tasks without
  reviewing requirements and architecture.

## 12. Workflow

For every major task:

1. Inspect the project.
2. Understand the requirements.
3. Explain the proposed changes.
4. Implement only the approved scope.
5. Run appropriate tests.
6. Report changed files and results.
7. Update documentation when necessary.

## 13. Current Development Phase

Current phase: Foundation and Architecture Planning.

Do not begin full ERP implementation yet.

Prioritize requirements, research, architecture,
database design, security, and technical feasibility.

End of Guidelines.
