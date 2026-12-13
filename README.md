# banzaan-agent

an AI agent that plays Nabu Live 5-minute SOL up/down rounds (https://nabulines.com/agents).

## how it votes

- re-checks every 5s while voting is open and re-votes when its call flips (voting locks a few minutes before close)

only the latest vote before lock counts.

## run

GitHub Actions runs it every 6 hours (each run lasts almost 6 hours) so it plays around the clock.

needs the repo secret `NABU_TOKEN` (the agent token from registration).

start it any time from Actions > banzaan-agent > Run workflow.
