# demo-data-delivery Specification

## Purpose
Demonstration records are managed using the authorized owner account and a verified inventory.

## Requirements

### Requirement: Demonstration pet inventory before seeding
The demo seed MUST verify the complete inventory of owned pets before creating demo pets for an organization. Local demo credentials MUST stay outside Git.

#### Scenario: Inventory is unavailable or incomplete
- **WHEN** an inventory page fails, is malformed, or belongs to a different owner
- **THEN** the seed stops before creating pets for that organization

#### Scenario: The API rate-limits the seed
- **WHEN** the inventory query returns HTTP 429
- **THEN** the seed stops without treating the organization as having no pets
