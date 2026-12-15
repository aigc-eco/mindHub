# Contributing to MindHub

Thank you for your interest in contributing to MindHub!

## How to Contribute

### Reporting Issues

- Use the [GitHub Issues](https://github.com/hehe/mindhub/issues) to report bugs or request features.
- Search existing issues before opening a new one.
- Include clear steps to reproduce, expected behavior, and actual behavior for bugs.

### Pull Requests

1. **Fork** the repository
2. **Create a branch** for your changes
3. **Commit changes** following [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`)
4. **Open a Pull Request** against the `main` branch

### Code Standards

- Go code must be formatted with `gofmt`
- Follow existing code style and patterns
- Write tests for new functionality
- Ensure all tests pass before submitting

### Development Setup

```bash
# Clone and set up
git clone https://github.com/hehe/mindhub.git
cd mindhub

# Fast development mode
make dev-start      # Start infrastructure
make dev-app        # Start backend (new terminal)
make dev-frontend   # Start frontend (new terminal)
```

### Running Tests

```bash
# Format code
make fmt

# Lint
make lint

# Run tests
make test
```

## License

By contributing, you agree that your contributions will be licensed under the MIT License.