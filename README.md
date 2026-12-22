# Gainflow for Dify

[Gainflow](https://gainflow.ai) is a web data API for AI agents. This plugin adds four tools to Dify workflows, chatflows and agents:

| Tool         | What it returns                                                                                                          | Credits                                                |
| ------------ | ------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------ |
| Scrape URL   | One public web page or PDF as Markdown, with optional extracted fields as JSON                                           | 1, or 2 for more complex pages, plus 4 with extraction |
| Search Web   | Titles, URLs and snippets for a query                                                                                    | 2                                                      |
| Map Site     | The page URLs found on one website, optionally filtered by a word                                                        | 1                                                      |
| Lookup Brand | A company's logos, colors, fonts, slogan and social links, plus KYB data (MCC, NAICS, SIC, legal entity) from its domain | 5                                                      |

Each tool returns a text answer and a JSON object, so the result can go straight into an LLM node or be read by later nodes.

## Setup

1. Create a Gainflow API key at https://app.gainflow.ai/api-keys. New accounts get 1,000 free credits a month.
2. In Dify, open Plugins, install Gainflow, then open its settings and paste the key into "Gainflow API key". Dify checks the key with a balance request that spends no credits.
3. Add the tools to an agent, or add a Gainflow node to a workflow or chatflow.

## Usage

- Scrape URL: set `url` to a page such as `https://gainflow.ai/pricing`. Set "Fields to extract" to get specific fields as JSON, for example "plan names and monthly prices". "Cache age limit" accepts a saved copy up to that many seconds old; `0` reads the page live.
- Search Web: set `query`, and `limit` from 1 to 20. Snippets can be out of date, so follow up with Scrape URL for the pages that matter.
- Map Site: set `url` to any page on a site, for example `https://docs.gainflow.ai`. Add a word to keep only matching URLs. `limit` goes up to 5000.
- Lookup Brand: set `domain` to a company domain such as `gainflow.ai`. Turn off "Include KYB audit" to get the brand kit only.

A typical agent flow is Search Web to find pages, then Scrape URL to read the best ones.

To check the text your agent will receive, [see an example page converted to Markdown](https://gainflow.ai/tools/website-to-markdown) and [inspect the Scrape URL response fields](https://docs.gainflow.ai/api-reference/scraping/scrape-a-page).

For Lookup Brand, [preview a brand kit](https://gainflow.ai/tools/brand-lookup). If you enable the KYB audit, [check how to review missing or conflicting evidence](https://docs.gainflow.ai/guides/website-kyb-api).

## Credentials and connection requirements

- Credential: one Gainflow API key.
- The plugin calls `https://api.gainflow.ai` over HTTPS and needs outbound access to that host. It has no other endpoint and no self-hosted mode.
- Errors from Gainflow, such as `INSUFFICIENT_CREDITS` or an invalid URL, are shown as the tool error with the Gainflow error code.

## Links

- Source repository: https://github.com/gainflow-ai/dify-plugin-gainflow
- Documentation: https://docs.gainflow.ai
- Privacy policy: [PRIVACY.md](PRIVACY.md) and https://gainflow.ai/privacy
- Contact: tech@gainflow.ai
