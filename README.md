# Urban Civic Issue Prioritization System

An AI-powered decision-support platform that automatically processes citizen complaints about civic issues, determines their severity through multi-modal analysis, and triggers appropriate escalation workflows while maintaining full transparency and accountability.

## Architecture

The system follows a microservices architecture with the following components:

### Core Services
- **API Gateway** (Port 8000): Routes requests, handles authentication, rate limiting
- **Complaint Ingestion** (Port 8001): Receives and validates multi-modal complaint data
- **Image Analysis** (Port 8002): Processes images using computer vision models
- **Voice Processing** (Port 8003): Converts speech to text and extracts urgency
- **Location Analysis** (Port 8004): Analyzes geographic context and sensitivity
- **Severity Calculator** (Port 8005): Combines analysis results using weighted algorithms
- **Escalation Engine** (Port 8006): Determines appropriate workflows and assignments
- **Notification Service** (Port 8007): Handles real-time updates to citizens and authorities
- **Audit Service** (Port 8008): Maintains complete decision trails and transparency reports
- **Integration Service** (Port 8009): Manages connections to municipal systems

### Infrastructure Services
- **PostgreSQL with PostGIS**: Primary database with geospatial capabilities
- **Redis**: Caching and session management
- **Prometheus**: Metrics collection and monitoring
- **Grafana**: Monitoring dashboards and visualization

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Python 3.11+ (for local development)
- Git

### Environment Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd urban-civic-issue-prioritization
```

2. Copy environment configuration:
```bash
cp .env.example .env
```

3. Edit `.env` file with your configuration:
   - Database credentials
   - Redis configuration
   - Google Cloud credentials (for voice processing)
   - Email settings (for notifications)
   - Municipal API settings (for integration)

### Running with Docker Compose

1. Start all services:
```bash
docker-compose up -d
```

2. Check service health:
```bash
# Check all services are running
docker-compose ps

# Check individual service health
curl http://localhost:8000/health  # API Gateway
curl http://localhost:8001/health  # Complaint Ingestion
# ... etc for other services
```

3. Access monitoring:
   - Prometheus: http://localhost:9090
   - Grafana: http://localhost:3000 (admin/admin)

### Local Development

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up database:
```bash
# Start only database and Redis
docker-compose up -d postgres redis

# Initialize database (will be done automatically by services)
```

3. Run individual services:
```bash
# API Gateway
cd services/api-gateway && python main.py

# Complaint Ingestion
cd services/complaint-ingestion && python main.py

# Other services...
```

## API Documentation

Once the services are running, you can access the interactive API documentation:

- API Gateway: http://localhost:8000/docs
- Complaint Ingestion: http://localhost:8001/docs
- Image Analysis: http://localhost:8002/docs
- Voice Processing: http://localhost:8003/docs
- Location Analysis: http://localhost:8004/docs
- Severity Calculator: http://localhost:8005/docs
- Escalation Engine: http://localhost:8006/docs
- Notification Service: http://localhost:8007/docs
- Audit Service: http://localhost:8008/docs
- Integration Service: http://localhost:8009/docs

## Configuration

### Environment Variables

The system uses environment variables for configuration. Key settings include:

#### Database Configuration
- `DATABASE_URL`: PostgreSQL connection string
- `DATABASE_POOL_SIZE`: Connection pool size (default: 10)
- `DATABASE_MAX_OVERFLOW`: Maximum pool overflow (default: 20)

#### Redis Configuration
- `REDIS_URL`: Redis connection string
- `REDIS_MAX_CONNECTIONS`: Maximum connections (default: 20)

#### Security Configuration
- `SECURITY_JWT_SECRET_KEY`: JWT signing key
- `SECURITY_JWT_EXPIRATION_HOURS`: Token expiration (default: 24)

#### File Upload Configuration
- `UPLOAD_MAX_FILE_SIZE`: Maximum file size in bytes (default: 10MB)
- `UPLOAD_ALLOWED_IMAGE_TYPES`: Comma-separated image MIME types
- `UPLOAD_ALLOWED_AUDIO_TYPES`: Comma-separated audio MIME types

#### AI Configuration
- `AI_CONFIDENCE_THRESHOLD`: Minimum confidence for AI decisions (default: 0.7)
- `GOOGLE_CLOUD_PROJECT`: Google Cloud project ID for voice processing
- `GOOGLE_APPLICATION_CREDENTIALS`: Path to GCP service account key

### Service Configuration

Each service can be configured independently through environment variables with service-specific prefixes.

## Development

### Project Structure
```
├── services/                 # Microservices
│   ├── api-gateway/         # API Gateway service
│   ├── complaint-ingestion/ # Complaint ingestion service
│   ├── image-analysis/      # Image analysis service
│   ├── voice-processing/    # Voice processing service
│   ├── location-analysis/   # Location analysis service
│   ├── severity-calculator/ # Severity calculation service
│   ├── escalation-engine/   # Escalation engine service
│   ├── notification-service/# Notification service
│   ├── audit-service/       # Audit service
│   └── integration-service/ # Integration service
├── shared/                  # Shared modules
│   ├── models/             # Data models
│   ├── config.py           # Configuration management
│   ├── database.py         # Database utilities
│   ├── redis_client.py     # Redis client
│   ├── logging.py          # Logging configuration
│   └── metrics.py          # Metrics collection
├── database/               # Database initialization
├── monitoring/             # Monitoring configuration
├── docker-compose.yml      # Docker Compose configuration
├── requirements.txt        # Python dependencies
└── .env.example           # Environment configuration template
```

### Code Quality

The project uses several tools for code quality:

- **Black**: Code formatting
- **isort**: Import sorting
- **mypy**: Type checking
- **pytest**: Testing framework
- **pre-commit**: Git hooks for quality checks

Run quality checks:
```bash
# Format code
black .
isort .

# Type checking
mypy shared/ services/

# Run tests
pytest
```

### Testing

The system includes comprehensive testing:

- **Unit Tests**: Test individual components and functions
- **Integration Tests**: Test service interactions
- **Property-Based Tests**: Test system properties with randomized inputs

Run tests:
```bash
# All tests
pytest

# Specific test types
pytest -m unit
pytest -m integration
pytest -m property_test
```

## Monitoring and Observability

### Metrics

The system collects comprehensive metrics using Prometheus:

- HTTP request metrics (count, duration, status codes)
- Complaint processing metrics (stages, duration)
- AI model inference metrics (duration, accuracy)
- Database operation metrics
- Cache operation metrics
- Error metrics

### Logging

Structured logging is implemented using structlog:

- JSON format for production
- Console format for development
- Request/response logging
- Audit logging for security events
- Error logging with stack traces

### Health Checks

Each service provides health check endpoints:
- `/health`: Service health status
- Dependencies status (database, Redis, external APIs)
- Service-specific health indicators

## Security

### Authentication and Authorization
- JWT-based authentication
- Role-based access control
- API key authentication for service-to-service communication

### Data Protection
- Database encryption at rest
- TLS encryption in transit
- Personal data anonymization
- Audit trails for all data access

### Rate Limiting
- Per-IP rate limiting
- Burst protection
- Service-level rate limiting

## Deployment

### Production Deployment

For production deployment:

1. Use environment-specific configuration
2. Enable TLS/SSL certificates
3. Configure proper database backups
4. Set up log aggregation
5. Configure monitoring alerts
6. Use container orchestration (Kubernetes)

### Scaling

The microservices architecture allows for horizontal scaling:

- Scale individual services based on load
- Use load balancers for high availability
- Implement database read replicas
- Use Redis clustering for cache scaling

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Run quality checks
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue in the repository
- Contact the development team
- Check the documentation and API specs