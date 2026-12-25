# Argo CD applications

Use one `Application` YAML file per service. Each application points to `services/<name>` in the remote repository and deploys to its own namespace. Start with manual sync and enable automation only when needed.
