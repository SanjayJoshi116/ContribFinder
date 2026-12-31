## ADDED Requirements

### Requirement: Admin files in production
With production settings the web server SHALL serve the styles and scripts of the administration interface itself, from files collected when the image is built, so that it works without a second web server. These answers SHALL carry the same security headers as the pages that use them. A path that names no collected file SHALL get HTTP 404.

#### Scenario: Style of the admin
- **WHEN** a browser requests a style file of the admin from the production image over HTTPS
- **THEN** it gets the file with the content type of a style sheet, `X-Content-Type-Options: nosniff` and a Content Security Policy

#### Scenario: File outside the collected ones
- **WHEN** a request asks for `/static/../config/settings/base.py`, also in encoded form
- **THEN** no file from outside the collected ones is returned
