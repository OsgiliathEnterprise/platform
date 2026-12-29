# Spec Delta

## ADDED Requirements

### Requirement: Authentication variable hash capacity
When multiple authentication-enabled virtual hosts generate long NGINX variable names, the rendered configuration SHALL provide sufficient `variables_hash_bucket_size` capacity and the complete multi-vhost configuration SHALL pass `nginx -t` before reload.

#### Scenario: Multiple authentication-enabled vhosts with long generated names
- **WHEN** several virtual hosts render authentication maps and long generated variable names alongside existing endpoints
- **THEN** the configuration has adequate hash-bucket capacity, `nginx -t` succeeds, and a valid reload does not leave `nginx-proxy` in a restart loop
