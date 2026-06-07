import { useNavigate } from "react-router-dom";

function Result() {
  const navigate = useNavigate();
  const finalStory = localStorage.getItem("finalStory") || "The adventure has ended.";

  const handleRestart = () => {
    navigate("/game");
  };

  const handleLogout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("finalStory");
    navigate("/login");
  };

  return (
    <div className="result-card">
      <h1>Final Ending</h1>
      <p className="story-text">{finalStory}</p>
      <div className="result-actions">
        <button className="secondary-button" onClick={handleRestart}>
          Play Again
        </button>
        <button className="primary-button" onClick={handleLogout}>
          Logout
        </button>
      </div>
    </div>
  );
}

export default Result;
