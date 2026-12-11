# Erasyntech ERP

**A Modular, Multi-Tenant SaaS ERP Platform**

Developed and managed by **Erasyntech**.

## 1. Product Vision

Erasyntech ERP is a long-term SaaS product designed to serve
businesses, companies, organizations, educational institutions,
and other industries.

The platform will provide a common ERP foundation with
industry-specific modules and customer-specific customization.

## 2. Core Technology

- ERP Framework: Tryton
- Programming Language: Python
- Database: PostgreSQL
- Knowledge Graph: Graphify
- Code Editor: Visual Studio Code
- AI Coding Agent: OpenCode
- Version Control: Git

## 3. Product Architecture

The platform will have three major functional layers:

1. Core ERP Modules
2. Industry-specific Modules
3. Customer-specific Custom Modules

## 4. SaaS Architecture Decisions

### Customer Onboarding

Selected: Hybrid Model.

Customers select their industry, receive the relevant ERP
package, enable additional modules, and request custom modules.

### Tenant Database Architecture

Selected: Database per Customer.

Each customer will have a separate PostgreSQL database.

A central SaaS Control Database will manage:

- Customer Registry
- Tenant Registry
- Subscription Management
- Module Entitlements
- Database Connection Registry
- Tenant Provisioning

### Application Server Architecture

Status: Pending decision.

Shared, dedicated, and hybrid application deployment
models are under consideration.

## 5. Initial Industry Coverage

- Manufacturing and Industrial
- Education and Training
- Retail and Trading
- NGO and Non-profit
- Healthcare
- Service and Corporate
- General Business

## 6. Bangladesh and International Markets

The platform will consider:

- Multi-currency
- Multi-language
- Localization
- Tax configuration
- Regional accounting requirements
- Local and international payment integrations
- Time zones
- Regional compliance requirements

Bangladesh-specific requirements and international
requirements will be researched and validated separately.

## 7. Development Principles

- Modular architecture
- Secure tenant isolation
- Maintainable code
- Reusable business logic
- Documented architecture decisions
- Automated testing
- Scalable infrastructure
- Backward-compatible upgrades

## 8. Project Structure

- planning/: Product planning and requirements
- research/: Framework and industry research
- decisions/: Architecture Decision Records
- docs/: Technical documentation
- graphify-out/: Graphify-generated outputs
- scripts/: Development and automation scripts
- platform/: SaaS platform components
- tryton-modules/: Custom Tryton modules

## 9. Current Project Status

Phase: Project Foundation and Architecture Planning.

Tryton implementation and Graphify integration
have not yet been completed.

All architecture decisions must be documented
before implementation.

---

**Product:** Erasyntech ERP  
**Owner:** Erasyntech  
**Repository Status:** Planning and Development Preparation
