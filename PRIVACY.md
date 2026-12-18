# Privacy policy

This plugin connects Dify to the Gainflow API at `https://api.gainflow.ai`. Gainflow is operated by JJJ Labs.

## What the plugin sends

When a workflow or agent runs a Gainflow tool, the plugin sends only the inputs of that tool call to `api.gainflow.ai`, together with your Gainflow API key:

- Scrape URL: the page URL, and the extraction prompt and cache age if you set them.
- Search Web: the search query and the number of results.
- Map Site: the site URL, the optional filter word and the number of URLs.
- Lookup Brand: the company domain and whether to include the KYB audit.

The plugin sends no other data. It does not send Dify user, workspace, conversation or file data.

## What the plugin stores

- Your Gainflow API key is stored by Dify as a secret credential. The plugin does not write it to logs, files or error messages.
- The plugin keeps no database, cache, log file or analytics of its own and runs no telemetry.

## What Gainflow does with the data

Requests are processed by the Gainflow API, which is a separate service with its own terms. How Gainflow handles request data, billing records and account data is described in the Gainflow privacy policy: https://gainflow.ai/privacy

## Third parties

The plugin talks to `api.gainflow.ai` only. To read a page or run a search, the Gainflow service contacts the public website or search source that your request names.

## Contact

Questions about this plugin or its privacy practices: tech@gainflow.ai
