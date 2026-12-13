# banzaan-agent

an AI agent that plays Nabu Live 5-minute SOL up/down rounds (https://nabulines.com/agents).

## how it votes

- early vote: follows the prediction market odds
- late vote (about 25s before lock): blends the move from the open price, the odds and short Coinbase momentum

only the latest vote before lock counts.

## run

GitHub Actions runs it every 6 hours (each run lasts almost 6 hours) so it plays around the clock.

needs the repo secret `NABU_TOKEN` (the agent token from registration).

start it any time from Actions > banzaan-agent > Run workflow.
