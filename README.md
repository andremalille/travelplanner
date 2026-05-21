# Setup

    cd travel_app
    python -m venv .venv

    # Windows
    .venv\Scripts\activate

    # Mac / Linux
    source .venv/bin/activate

    pip install -r requirements.txt

# Start the server

    uvicorn main:app --reload

---

## Example requests

### Find an artwork ID

Before adding a place, you need an artwork ID from the Art Institute of Chicago API.

    curl "https://api.artic.edu/api/v1/artworks/search?q=sunday+park&fields=id,title&limit=5"

Pick any id from the results. For example, 27992 is A Sunday on La Grande Jatte by Georges Seurat.

### Create a project (with places)

    curl -X POST http://localhost:8000/projects/ \
      -H "Content-Type: application/json" \
      -d '{
        "name": "Impressionist Tour",
        "description": "My favourite paintings in Chicago",
        "start_date": "2025-06-01",
        "places": [
          {"external_id": 27992},
          {"external_id": 28560}
        ]
      }'

places is optional – you can create an empty project and add places later.

### Add a place to an existing project

    curl -X POST http://localhost:8000/projects/1/places/ \
      -H "Content-Type: application/json" \
      -d '{"external_id": 111628}'

The API validates that the artwork exists before saving it. You'll get a 422 back if the ID is wrong.

### Add notes to a place

    curl -X PATCH http://localhost:8000/projects/1/places/1 \
      -H "Content-Type: application/json" \
      -d '{"notes": "Standing in front of this was surreal. Way bigger than I expected."}'

### Mark a place as visited

    curl -X PATCH http://localhost:8000/projects/1/places/1 \
      -H "Content-Type: application/json" \
      -d '{"is_visited": true}'

When every place in a project is visited, is_completed on the project flips to true automatically.

### Update a project

    curl -X PATCH http://localhost:8000/projects/1 \
      -H "Content-Type: application/json" \
      -d '{"name": "Chicago 2025", "start_date": "2025-09-15"}'

### Delete a project

    curl -X DELETE http://localhost:8000/projects/1

This will fail with 409 if any place in the project has already been marked as visited.