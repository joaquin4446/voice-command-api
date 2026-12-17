from fastapi import APIRouter, HTTPException, status

from src.app.schemas.voice import Task, TaskCreate, TaskReplace, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])

# Process-local storage only. The counter is intentionally not derived from the
# current list, so deleting a task never causes its ID to be reused.
tasks: list[dict[str, int | str | bool]] = []
_next_task_id = 1


@router.get("", response_model=list[Task])
def get_tasks() -> list[Task]:
    return [Task.model_validate(task) for task in tasks]


@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate) -> Task:
    global _next_task_id

    task = {"id": _next_task_id, **payload.model_dump()}
    _next_task_id += 1
    tasks.append(task)
    return Task.model_validate(task)


@router.put("/{task_id}", response_model=Task)
def replace_task(
    task_id: int,
    payload: TaskReplace,
) -> Task:
    index = _find_task_index(task_id)
    tasks[index] = {"id": task_id, **payload.model_dump()}
    return Task.model_validate(tasks[index])


@router.patch("/{task_id}", response_model=Task)
def update_task(
    task_id: int,
    payload: TaskUpdate,
) -> Task:
    index = _find_task_index(task_id)
    tasks[index].update(payload.model_dump(exclude_unset=True))
    return Task.model_validate(tasks[index])


@router.delete("/{task_id}")
def delete_task(task_id: int) -> dict[str, str]:
    index = _find_task_index(task_id)
    tasks.pop(index)
    return {"message": f"Task {task_id} deleted successfully"}


def _find_task_index(task_id: int) -> int:
    for index, task in enumerate(tasks):
        if task["id"] == task_id:
            return index
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Task {task_id} not found",
    )
