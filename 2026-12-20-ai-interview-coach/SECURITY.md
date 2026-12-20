# Privacy and security

The static app has no account system, application server, analytics or client secrets. The hosting provider still handles web requests. The app uses plain text rendering and a restrictive content policy. Résumé text is compared with a fixed skills list in the browser. Do not paste private identifiers or company secrets. Close the tab when finished.

Voice features depend on the device and browser provider. A separate confirmation precedes microphone activation. Use keyboard input for private practice. No audio is recorded by the app.

Run only reviewed model code. Exported model parameters are stored in a JavaScript asset. The Semgrep rules cover selected execution and unsafe DOM or network patterns only. Report concerns privately to the repository owner with synthetic reproduction steps.

Session reports are created as plain text in the browser. They include skill names used in personalized prompts but omit raw résumé text and answers by default. Opting into answer export also includes dictated answers and anything confidential typed into them. Refreshing the page does not remove downloaded files. Review the file before sharing it.
