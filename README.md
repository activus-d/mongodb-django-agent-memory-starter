# Django AI Agent Memory: Starter App

This is the starting app for the tutorial *Give Your Django App's Agent Long-Term Memory*. Ivy, an artificial intelligence (AI) support assistant, answers from help articles but forgets you in a new chat. The tutorial gives her that memory.

Ivy works for Juniper & Pine, a fictional online home goods store. Django saves chats and help articles in MongoDB Atlas, and Ivy runs on MongoDB Agent Engine.

## What This Repository Contains

The repository holds the Django site, the agent, and the memory settings:

| Path | What it contains |
| --- | --- |
| `django-site/` | The Django project, chat page, migrations, and six help articles |
| `agents/django-assistant/` | Ivy's system prompt, search tool, and Agent Engine configuration |
| `project-config.yaml` | Memory service settings, with memory extraction turned off |

## Prerequisites

You need a paid Atlas cluster, two service keys, and the following tools:

- Git and Python 3.12 or later
- A [MongoDB Atlas project](https://www.mongodb.com/cloud/atlas/register) with an M10 cluster or higher
- The [Agent Engine command-line interface (CLI)](https://www.mongodb.com/docs/agentengine/build/install-authenticate/), installed and signed in
- An [OpenRouter application programming interface (API) key](https://openrouter.ai/settings/keys) with credits, because Ivy uses the paid Claude Haiku 5.5 model
- A [Voyage AI API key](https://www.mongodb.com/docs/voyageai/) for the memory steps in the tutorial

On Windows, run the commands in Windows Subsystem for Linux (WSL).

A Flex cluster can't run the finished app. It allows [10 search indexes](https://www.mongodb.com/docs/atlas/atlas-search/about/feature-compatibility/), while the app and the memory service need 11. Atlas bills an M10 cluster while it exists.

## Set Up Django and Load the Articles

Django needs a database user, your computer on the access list, and a connection string. In Atlas, go to **SECURITY > Database & Network Access > Database Users** and create a database user. Then go to **SECURITY > Database & Network Access > IP Access List** and add your current Internet Protocol (IP) address. Finally, copy the cluster's Python driver connection string.

Clone the repository, create a virtual environment, and install the dependencies:

```bash
git clone https://github.com/activus-d/mongodb-django-agent-memory-starter.git
cd mongodb-django-agent-memory-starter/django-site
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `MONGODB_URI` in `django-site/.env` to your connection string. Percent-encode reserved characters in the username or password. Leave the four `AE_` entries blank until you create the service account.

Create the collections and load the help articles:

```bash
python manage.py migrate
python manage.py load_articles
```

In Atlas, go to **DATABASE > Search & Vector Search**. Check that `help_articles_search` is ready and queryable.

## Deploy Ivy to Agent Engine

Agent Engine runs Ivy, and two project secrets let her reach your cluster and her model. Move from `django-site` to the agent folder and register the workspace. Select the project that holds your cluster:

```bash
cd ../agents/django-assistant
agentengine init
```

Set the two secrets. `MONGODB_URI` holds the same connection string, and `LLM_API_KEY` holds your OpenRouter key:

```bash
agentengine secret set MONGODB_URI --project-scope
agentengine secret set LLM_API_KEY --project-scope
```

Connect the workspace to your cluster. Keep the existing connection string when asked, and approve the IP access list entries:

```bash
agentengine atlas setup
```

Check the connection before you deploy. The Atlas link should show `linked`, and `egress sync` should show `ok`. The `egress sync` process lets Agent Engine reach your cluster, and it can take several minutes.

```bash
agentengine atlas status
```

Build and deploy Ivy:

```bash
agentengine build
agentengine deploy
```

## Connect Django to Ivy

Django calls Ivy with a service account, so you create one and copy its values. In [Agent Engine](https://agentengine.mongodb.com/), open your project's **Project Settings** and turn on **Atlas service account pairing**. Then create the account from the agent folder:

```bash
agentengine service-account create django-chat \
  --role PROJECT_OWNER \
  --secret-expires-in 24h \
  --json
```

Save `atlas_service_account_id` for cleanup.

Fill in `django-site/.env` with the following values:

| Variable | Value |
| --- | --- |
| `AE_CLIENT_ID` | `service_account.client_id` from the command output |
| `AE_CLIENT_SECRET` | `client_secret` from the command output |
| `AE_PROJECT_ID` | `service_account.project_id` from the command output |
| `AE_WORKSPACE_ID` | `workspace_id` from `agents/django-assistant/.agentengine/state.json` |

Return to `django-site` and activate the virtual environment:

```bash
cd ../../django-site
source .venv/bin/activate
```

Start the development server. Use the `--insecure` flag only on your own computer:

```bash
python manage.py runserver --insecure
```

## Check the Chat

The starter works when Ivy answers from the articles and forgets you in a new chat. Open the [chat page](http://127.0.0.1:8000/) and try the following checks:

- **Gift wrapping:** Ask "How much does gift wrapping cost?" Ivy quotes $4 per order.
- **Lit candle:** Ask "Can I return a candle I've already lit?" Ivy allows it only if it arrived damaged.
- **New chat:** Share a favorite color, select **New chat**, and ask for the color. Ivy doesn't know it.

If you see "The assistant is busy", wait one minute and send the message again. The message means that every sandbox, the container that runs a chat, is in use.

## Clean Up

Delete the resources you created to stop the charges. Run these commands from the agent folder, using the values in `django-site/.env`. For `<context-name>`, run `agentengine context list`. Copy the `NAME` from the row whose `PROJECT` column shows your `AE_PROJECT_ID`:

```bash
agentengine workspace delete <workspace-id> --yes
agentengine service-account delete <client-id> --context <context-name>
agentengine secret delete MONGODB_URI --project-scope --context <context-name>
agentengine secret delete LLM_API_KEY --project-scope --context <context-name>
```

Then finish the cleanup:

- Delete the cluster in Atlas.
- Turn off **Atlas service account pairing** in the Agent Engine **Project Settings**.
- Go to **SECURITY > Database & Network Access > IP Access List** and remove the entries you no longer need.
- Revoke any API key you created only for this app.
