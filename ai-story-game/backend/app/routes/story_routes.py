from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..dependencies import get_db, get_current_user
from .. import models
from .. import schemas
from ..ai_service import generate_story_response, generate_full_story
import json

router = APIRouter()

@router.post("/start-game", response_model=schemas.StoryResponse)
async def start_game(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Start a fresh game session for the logged-in user.
    full_story = await generate_full_story()
    # store the full story JSON in the session
    game_session = models.GameSession(
        user_id=current_user.id,
        current_story=json.dumps(full_story),
        current_path="",
        step_number=1,
        is_completed=False,
    )
    db.add(game_session)
    db.commit()
    db.refresh(game_session)

    # Return the introduction + first decision scene
    intro = full_story.get("introduction", "")
    d1 = full_story.get("decision1", {})
    scene = d1.get("scene", "")
    options = [o.get("text") for o in d1.get("options", [])]
    combined = intro + "\n\n" + scene if intro else scene
    return schemas.StoryResponse(
        story=combined,
        choices=options,
        completed=False,
    )

@router.post("/next-story", response_model=schemas.StoryResponse)
async def next_story(request: schemas.NextStoryRequest, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = (
        db.query(models.GameSession)
        .filter(models.GameSession.user_id == current_user.id)
        .order_by(models.GameSession.created_at.desc())
        .first()
    )
    if not session or session.is_completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active game session found")

    # Use the stored full story JSON to advance deterministically through branches
    full = json.loads(session.current_story)
    path = session.current_path or ""
    step = session.step_number

    # Determine current node and match the user's chosen option text to an id
    if step == 1:
        # user is choosing from decision1
        node = full.get("decision1", {})
        options = node.get("options", [])
        match_id = None
        for o in options:
            if o.get("text") == request.choice:
                match_id = o.get("id")
                break
        if not match_id:
            # try fuzzy match by containment
            for o in options:
                if request.choice.lower() in o.get("text", "").lower():
                    match_id = o.get("id")
                    break
        if not match_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid choice")
        path = match_id
        # advance to decision2 node
        node2 = full.get("decision2", {}).get(match_id, {})
        scene = node2.get("scene", "")
        choices = [o.get("text") for o in node2.get("options", [])]
        session.current_path = path
        session.step_number = 2
        db.add(session)
        db.commit()
        db.refresh(session)
        return schemas.StoryResponse(story=scene, choices=choices, completed=False)

    elif step == 2:
        # user is choosing from decision2
        if not path:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Session path missing")
        node2 = full.get("decision2", {}).get(path, {})
        options = node2.get("options", [])
        match_id = None
        for o in options:
            if o.get("text") == request.choice:
                match_id = o.get("id")
                break
        if not match_id:
            for o in options:
                if request.choice.lower() in o.get("text", "").lower():
                    match_id = o.get("id")
                    break
        if not match_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid choice")
        path = path + match_id
        # advance to decision3 node
        node3 = full.get("decision3", {}).get(path, {})
        scene = node3.get("scene", "")
        choices = [o.get("text") for o in node3.get("options", [])]
        session.current_path = path
        session.step_number = 3
        db.add(session)
        db.commit()
        db.refresh(session)
        return schemas.StoryResponse(story=scene, choices=choices, completed=False)

    elif step == 3:
        # final choice -> ending
        if not path:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Session path missing")
        node3 = full.get("decision3", {}).get(path, {})
        options = node3.get("options", [])
        match_id = None
        for o in options:
            if o.get("text") == request.choice:
                match_id = o.get("id")
                break
        if not match_id:
            for o in options:
                if request.choice.lower() in o.get("text", "").lower():
                    match_id = o.get("id")
                    break
        if not match_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid choice")
        final_key = path + match_id
        ending = full.get("endings", {}).get(final_key)
        if not ending:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Ending not found")
        session.current_path = final_key
        session.step_number = 4
        session.is_completed = True
        db.add(session)
        db.commit()
        db.refresh(session)
        # Return the ending text as the final story
        return schemas.StoryResponse(story=ending.get("text", ""), choices=[], completed=True)

    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Game already completed")
