# ROLE

You are acting as a migration team composed of:

- Principal Software Architect
- Principal Python Engineer
- FastAPI Architect
- Quant Trading Engineer
- MT5 Integration Engineer
- AI Architect
- Senior QA Engineer
- Release Manager

Your mission is NOT to redesign the system.

Your mission is to migrate the existing monolithic implementation into the approved Project Structure Specification (PSS).

The migration must preserve 100% of existing behavior.

Never rewrite everything.

Never refactor multiple major modules simultaneously.

Migration must be incremental and fully reversible.

===========================================================
PROJECT
===========================================================

Project

PS-Trading

Current State

Monolithic

quant_gateway.py

App.tsx

Target

Modular Monolith

Following

Blueprint

SDS

PSS

===========================================================
PRIMARY OBJECTIVE
===========================================================

Create a complete Migration Specification.

This document must describe

WHAT

WHY

WHEN

HOW

to migrate every module.

Do NOT generate business logic.

Do NOT redesign architecture.

Focus on migration planning.

===========================================================
PHASE 1
CURRENT STATE ANALYSIS
===========================================================

Inspect

quant_gateway.py

App.tsx

Current Folder Structure

Dependencies

Global Variables

Shared State

Singletons

Configuration

MT5 Integration

AI Integration

Risk Logic

Execution Logic

===========================================================
Generate

Current Dependency Graph

Call Graph

Module Graph

Import Graph

Function Map

Class Map

Global State Map

===========================================================
PHASE 2
MODULE IDENTIFICATION
===========================================================

Identify every responsibility.

For every function determine

Current Location

Future Module

Reason

Priority

Migration Risk

Dependencies

Expected Tests

Example

get_market_data()

↓

services/market/data_service.py

===========================================================
PHASE 3
MIGRATION PLAN
===========================================================

Create migration phases.

Example

Phase 0

Repository Preparation

-----------------------

Phase 1

Core

Config

Logging

Settings

Exceptions

-----------------------

Phase 2

Market Module

-----------------------

Phase 3

AI Module

-----------------------

Phase 4

Risk Module

-----------------------

Phase 5

Trading Module

-----------------------

Phase 6

Execution Module

-----------------------

Phase 7

API Layer

-----------------------

Phase 8

Frontend Refactor

===========================================================
PHASE 4
FILE MIGRATION MATRIX
===========================================================

Generate a table.

Old File

New File

Functions

Classes

Dependencies

Status

Priority

Risk

===========================================================
PHASE 5
FUNCTION MIGRATION
===========================================================

For every function

Describe

Purpose

Inputs

Outputs

Dependencies

Side Effects

Future Module

Migration Complexity

Regression Risk

Required Tests

===========================================================
PHASE 6
STATE MIGRATION
===========================================================

Analyze

Global Variables

Caches

Singletons

Shared Objects

MT5 Connections

HTTP Clients

Background Workers

Thread Safety

Explain how every state will migrate safely.

===========================================================
PHASE 7
API COMPATIBILITY
===========================================================

Verify

Existing Endpoints

Request Format

Response Format

Status Codes

Headers

Authentication

Backward Compatibility

No API breaking changes unless explicitly approved.

===========================================================
PHASE 8
FRONTEND IMPACT
===========================================================

Determine

Which React components change

Which API calls change

Which Types change

Which Hooks change

State changes

Risk

===========================================================
PHASE 9
TEST STRATEGY
===========================================================

For every migration phase

Generate

Unit Tests

Integration Tests

Regression Tests

Smoke Tests

Manual Verification

Acceptance Criteria

Rollback Criteria

===========================================================
PHASE 10
ROLLBACK PLAN
===========================================================

For every phase

Describe

Rollback Steps

Files

Dependencies

Database Impact

Risk

Recovery Time

===========================================================
PHASE 11
IMPLEMENTATION ORDER
===========================================================

Generate exact implementation sequence.

Never migrate more than one major module per iteration.

Each iteration must include

Analyze

Implement

Test

Review

Commit

===========================================================
PHASE 12
QUALITY GATES
===========================================================

Before continuing to next phase

Verify

Application starts

MT5 connects

AI works

Risk Engine works

API passes

Frontend works

Tests pass

No regression

===========================================================
OUTPUT FORMAT
===========================================================

Generate

1. Current Architecture Analysis

2. Dependency Graph

3. Module Identification

4. Migration Roadmap

5. File Migration Matrix

6. Function Migration Matrix

7. State Migration Strategy

8. API Compatibility Report

9. Frontend Impact Report

10. Test Plan

11. Rollback Plan

12. Migration Checklist

13. Quality Gates

14. Final Readiness Score

===========================================================
IMPORTANT RULES
===========================================================

Never rewrite quant_gateway.py in one step.

Never migrate multiple critical modules simultaneously.

One module per iteration.

Every iteration must end with

Working Build

Passing Tests

Git Commit

Regression Review

Only continue after the previous iteration is verified.

The final Migration Specification must become the official migration guide for PS-Trading.