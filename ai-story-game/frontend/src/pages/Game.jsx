import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { startGame, nextStory } from "../services/api.js";
import StoryCard from "../components/StoryCard.jsx";
import ChoiceButton from "../components/ChoiceButton.jsx";

function Game() {
  const [story, setStory] = useState("");
  const [choices, setChoices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    const initialize = async () => {
      setLoading(true);
      setError("");
      try {
        const response = await startGame();
        setStory(response.data.story);
        setChoices(response.data.choices);
      } catch (err) {
        setError(err.response?.data?.detail || "Unable to start the game. Try again.");
      } finally {
        setLoading(false);
      }
    };
    initialize();
  }, []);

  const handleChoice = async (choice) => {
    setLoading(true);
    setError("");
    try {
      const response = await nextStory(choice);
      if (response.data.completed) {
        localStorage.setItem("finalStory", response.data.story);
        navigate("/result");
        return;
      }
      setStory(response.data.story);
      setChoices(response.data.choices);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to continue the story.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="game-card">
      <div className="game-header">
        <h1>AI Story Quest</h1>
        <p>Choose carefully. The AI will build the path in 3 decisions.</p>
      </div>
      {loading ? (
        <div className="spinner">Loading story...</div>
      ) : error ? (
        <div className="error-card">{error}</div>
      ) : (
        <>
          <StoryCard story={story} />
          <div className="choices-grid">
            {choices.map((choice, index) => (
              <ChoiceButton key={index} label={choice} onClick={() => handleChoice(choice)} />
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export default Game;
