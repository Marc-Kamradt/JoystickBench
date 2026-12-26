# Security and data handling

Please report suspected vulnerabilities privately through the hosting
platform's security reporting feature when enabled, or contact the maintainer
privately. Include the affected version, a minimal synthetic example and
the observed impact. Exclude credentials, recordings and model files.

## Trust boundaries

- Run `collect` only with a trusted local server. It sends prompts and menus
  to a loopback port. A local service can forward data independently.
- Treat files, standard input and local services as trusted for resource use.
  The command line is designed for local experiments. Keep it off public ports.
- Checkpoints store numeric JSON arrays. Validate their provenance before use.
  Digests detect changed data when compared with a trusted reference.
- Give each run and collector a separate destination. Concurrent writers to
  the same output are unsupported.
- Keep output directories private. The default ignore rules reduce accidental
  commits. Review tracked files and archives separately.
