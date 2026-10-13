# Personal Fantasy Football Assistant

A private, single-user tool that helps me manage my own Yahoo Fantasy Football team.

## What it does

- Reads my league's settings, my roster, and the available player pool (read-only).
- Combines that with public NFL injury and usage data from Sleeper and nflverse.
- Sends me a weekly waiver recommendation summary and injury alerts by private message.

## What it does not do

- It does not add, drop, trade, or change lineups. I make every transaction myself in the Yahoo Fantasy app.
- It has no users other than me. It is not sold, distributed, or published as an app.
- It does not share or publish any Yahoo data. Data stays on my own computer.

## Usage volume

A few scheduled requests per day, plus checks before NFL game windows. Well under a few hundred API calls per week.

## Data sources

- Yahoo Fantasy Sports API (read-only, pending approval)
- [Sleeper API](https://docs.sleeper.com/) for injury status and trending players
- [nflverse](https://nflverse.nflverse.com/) for snap counts, targets, and player ID mapping
