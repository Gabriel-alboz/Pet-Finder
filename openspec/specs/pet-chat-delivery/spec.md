# pet-chat-delivery Specification

## Purpose
Adopters can contact the owning NGO from a pet before requesting adoption.

## Requirements

### Requirement: Conversation before an adoption request
Communication MUST allow an authenticated adopter to start a conversation about an available pet with its current owner. The backend MUST reuse the conversation for the same adopter, pet and organization.

#### Scenario: Adopter starts a conversation from a pet
- **WHEN** an authenticated adopter selects an available pet
- **THEN** the backend resolves the organization from the pet and returns one conversation shared with that organization

#### Scenario: Adopter opens the chat again from a request
- **WHEN** an authorized participant opens the conversation for a request with the same adopter, pet and organization
- **THEN** the backend returns the existing conversation and its history
