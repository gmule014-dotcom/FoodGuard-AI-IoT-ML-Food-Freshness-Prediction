
import { useEffect, useState } from "react";
import axios from "axios";
import {
  Leaf, LayoutDashboard, Activity, Database, BrainCircuit,
  RefreshCw, Thermometer, Droplets, Wind, FlaskConical,
  Clock, CheckCircle2, AlertCircle, Loader2
} from "lucide-react";

import {
  ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend
} from "recharts";

import "./App.css";

const API_URL = "http://localhost:5000/api";

const FOOD_OPTIONS = [
  {
    group: "Fruits",
    items: ["Apple", "Banana", "Mango", "Orange", "Tomato"]
  },
  {
    group: "Vegetables",
    items: ["Potato", "Onion", "Carrot", "Cucumber"]
  },
  {
    group: "Dairy",
    items: ["Milk", "Paneer"]
  },
  {
    group: "Meat",
    items: ["Chicken", "Fish", "Beef"]
  }
];

const initialForm = {
  fruit_type: "Banana",
  mq135: 1200,
  mq3: 900,
  mq4: 800,
  temperature: 25,
  humidity: 65,
  days_stored: 2
};

function displayDays(value) {
  if (value === null || value === undefined || value === "") {
    return "Not available";
  }

  const number = Number(value);

  return Number.isFinite(number)
    ? `${number} days`
    : "Not available";
}

function App() {
  const [predictions, setPredictions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [predicting, setPredicting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [form, setForm] = useState(initialForm);

  // Fetch prediction history
  const fetchPredictions = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await axios.get(
        `${API_URL}/predictions`
      );

      setPredictions(response.data.predictions || []);

    } catch (err) {
      setError(
        err.response?.data?.message ||
        "Unable to connect to FoodGuard backend. Check that Node.js and MongoDB are running."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPredictions();
  }, []);

  // Handle form changes
  const handleChange = (event) => {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]:
        name === "fruit_type"
          ? value
          : Number(value)
    }));
  };

  // Generate AI prediction
  const handlePrediction = async (event) => {
    event.preventDefault();

    try {
      setPredicting(true);
      setError("");
      setMessage("");

      await axios.post(
        `${API_URL}/predict`,
        form
      );

      setMessage(
        "Prediction generated and saved successfully."
      );

      await fetchPredictions();

    } catch (err) {
      setError(
        err.response?.data?.message ||
        "Prediction failed. Check the FastAPI and Node.js terminals."
      );
    } finally {
      setPredicting(false);
    }
  };

  const latest = predictions[0];

  const total = predictions.length;

  const freshCount = predictions.filter(
    (p) => p.predicted_freshness === "Fresh"
  ).length;

  const semiFreshCount = predictions.filter(
    (p) => p.predicted_freshness === "Semi-Fresh"
  ).length;

  const spoiledCount = predictions.filter(
    (p) => p.predicted_freshness === "Spoiled"
  ).length;

  // Chart data
  const chartData = [
    {
      name: "Fresh",
      value: freshCount,
      color: "#34D399"
    },
    {
      name: "Semi-Fresh",
      value: semiFreshCount,
      color: "#FBBF24"
    },
    {
      name: "Spoiled",
      value: spoiledCount,
      color: "#F87171"
    }
  ];

  // Freshness styling
  const freshnessClass = (status) => {
    if (status === "Fresh") return "fresh";
    if (status === "Semi-Fresh") return "semi-fresh";
    if (status === "Spoiled") return "spoiled";

    return "";
  };

  // Sensor cards
  const sensorCards = [
    {
      name: "MQ135 Gas Sensor",
      value: latest?.sensor_readings?.mq135,
      unit: "ADC",
      icon: Wind
    },
    {
      name: "MQ3 Alcohol Sensor",
      value: latest?.sensor_readings?.mq3,
      unit: "ADC",
      icon: FlaskConical
    },
    {
      name: "MQ4 Methane Sensor",
      value: latest?.sensor_readings?.mq4,
      unit: "ADC",
      icon: Activity
    },
    {
      name: "Temperature",
      value: latest?.sensor_readings?.temperature,
      unit: "°C",
      icon: Thermometer
    },
    {
      name: "Humidity",
      value: latest?.sensor_readings?.humidity,
      unit: "%",
      icon: Droplets
    },
    {
      name: "Storage Days",
      value: latest?.sensor_readings?.days_stored,
      unit: "days",
      icon: Clock
    }
  ];

  const shelfLifeStatus = latest?.shelf_life_status;
  const shelfLifeWarning = latest?.shelf_life_warning;

  return (
    <div className="app-shell">

      {/* Sidebar */}
      <aside className="sidebar">

        <div className="brand">
          <div className="brand-icon">
            <Leaf size={25} />
          </div>

          <div>
            <h2>FoodGuard</h2>
            <span>AI MONITORING SYSTEM</span>
          </div>
        </div>

        <div className="sidebar-label">
          MENU
        </div>

        <nav>
          <a href="#dashboard" className="nav-link active">
            <LayoutDashboard size={19} />
            Dashboard
          </a>

          <a href="#sensors" className="nav-link">
            <Activity size={19} />
            Sensor Monitoring
          </a>

          <a href="#prediction" className="nav-link">
            <BrainCircuit size={19} />
            AI Prediction
          </a>

          <a href="#history" className="nav-link">
            <Database size={19} />
            Prediction History
          </a>
        </nav>

        <div className="sidebar-footer">
          <div className="online-dot"></div>

          <span>FoodGuard Backend</span>

          <strong>
            {error ? "Check connection" : "API connected*"}
          </strong>

          <small>
            *Connection is checked when data is requested
          </small>
        </div>

      </aside>

      {/* Main Content */}
      <main className="main-content">

        {/* Header */}
        <header className="topbar">

          <div>
            <span className="breadcrumb">
              FoodGuard / Overview
            </span>

            <h1>Dashboard Overview</h1>

            <p>
              Food freshness and remaining shelf-life monitoring
            </p>
          </div>

          <button
            className="refresh-btn"
            onClick={fetchPredictions}
            disabled={loading}
          >
            {loading ? (
              <Loader2 className="spin" size={17} />
            ) : (
              <RefreshCw size={17} />
            )}

            Refresh Data
          </button>

        </header>

        {/* Alerts */}
        {error && (
          <div className="alert error-alert">
            <AlertCircle size={18} />
            {error}
          </div>
        )}

        {message && (
          <div className="alert success-alert">
            <CheckCircle2 size={18} />
            {message}
          </div>
        )}

        {/* Statistics */}
        <section id="dashboard" className="stats-grid">

          <div className="stat-card">
            <div className="stat-top">
              <span>Total Predictions</span>
              <Database />
            </div>

            <h2>{total}</h2>
            <small>Saved database records</small>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Fresh</span>
              <CheckCircle2 className="green-icon" />
            </div>

            <h2 className="green-text">
              {freshCount}
            </h2>

            <small>Fresh classifications</small>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Semi-Fresh</span>
              <Activity className="yellow-icon" />
            </div>

            <h2 className="yellow-text">
              {semiFreshCount}
            </h2>

            <small>Semi-fresh classifications</small>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Spoiled</span>
              <AlertCircle className="red-icon" />
            </div>

            <h2 className="red-text">
              {spoiledCount}
            </h2>

            <small>Spoiled classifications</small>
          </div>

        </section>

        {/* Latest Prediction */}
        <section className="content-grid">

          <div className="panel latest-panel">

            <div className="panel-heading">
              <div>
                <h3>Latest AI Prediction</h3>
                <p>Most recent saved prediction</p>
              </div>

              <BrainCircuit size={23} />
            </div>

            {loading ? (
              <Loader2 className="spin" />
            ) : latest ? (
              <>

                <div className="prediction-result">

                  <span className="muted-label">
                    DETECTED FRESHNESS
                  </span>

                  <h2 className={freshnessClass(
                    latest.predicted_freshness
                  )}>
                    {latest.predicted_freshness}
                  </h2>

                  <span className="fruit-name">
                    {latest.fruit_type}
                  </span>

                </div>

                <div className="prediction-details">

                  <div>
                    <span>Estimated Remaining Shelf Life</span>

                    <strong>
                      {displayDays(
                        latest.remaining_shelf_life_days
                      )}
                    </strong>
                  </div>

                  <div>
                    <span>Tree Voting Agreement</span>

                    <strong>
                      {latest.voting_agreement_percentage === null ||
                      latest.voting_agreement_percentage === undefined
                        ? "Not available"
                        : `${latest.voting_agreement_percentage}%`}
                    </strong>
                  </div>

                </div>

                {/* Shelf Life Warning */}
                <div className="shelf-life-note">

                  <strong>
                    {shelfLifeStatus === "synthetic_demo_only"
                      ? "Synthetic demo estimate"
                      : shelfLifeStatus === "experimental_model_unvalidated"
                        ? "Experimental estimate — unvalidated"
                        : "Shelf-life estimate status"}
                  </strong>

                  <p>
                    {shelfLifeWarning ||
                      "This shelf-life output is generated by an experimental model and has not been validated using real food-storage measurements."}
                  </p>

                </div>

              </>
            ) : (
              <p className="empty-state">
                No predictions available yet.
              </p>
            )}

          </div>

          {/* Freshness Chart */}
          <div className="panel chart-panel">

            <div className="panel-heading">
              <div>
                <h3>Freshness Distribution</h3>
                <p>Based on saved predictions</p>
              </div>

              <Activity size={22} />
            </div>

            {total > 0 ? (
              <ResponsiveContainer width="100%" height={230}>

                <PieChart>

                  <Pie
                    data={chartData}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={58}
                    outerRadius={85}
                    paddingAngle={5}
                  >
                    {chartData.map((entry) => (
                      <Cell
                        key={entry.name}
                        fill={entry.color}
                      />
                    ))}
                  </Pie>

                  <Tooltip />
                  <Legend />

                </PieChart>

              </ResponsiveContainer>
            ) : (
              <p className="empty-state">
                No chart data available.
              </p>
            )}

          </div>

        </section>

        {/* Sensor Monitoring */}
        <section
          id="sensors"
          className="panel sensor-panel"
        >

          <div className="panel-heading">
            <div>
              <h3>Sensor Monitoring</h3>
              <p>Latest recorded sensor readings</p>
            </div>

            <Activity size={22} />
          </div>

          <div className="sensor-grid">

            {sensorCards.map((sensor) => {

              const Icon = sensor.icon;

              return (
                <div
                  className="sensor-card"
                  key={sensor.name}
                >

                  <div className="sensor-icon">
                    <Icon size={21} />
                  </div>

                  <span>{sensor.name}</span>

                  <h3>
                    {sensor.value ?? "--"}

                    <small>
                      {sensor.unit}
                    </small>
                  </h3>

                </div>
              );
            })}

          </div>

          <p className="data-note">
            These are the latest stored readings, not necessarily
            live hardware measurements. Gas sensor values are raw
            ADC readings.
          </p>

        </section>

        {/* Prediction Form */}
        <section
          id="prediction"
          className="panel form-panel"
        >

          <div className="panel-heading">
            <div>
              <h3>
                AI Freshness & Shelf-Life Prediction
              </h3>

              <p>
                Enter sensor readings to run both model predictions
              </p>
            </div>

            <BrainCircuit size={22} />
          </div>

          <form onSubmit={handlePrediction}>

            <div className="form-grid">

              {/* Food Selection */}
              <div className="form-field">

                <label>Food Type</label>

                <select
                  name="fruit_type"
                  value={form.fruit_type}
                  onChange={handleChange}
                >

                  {FOOD_OPTIONS.map((group) => (
                    <optgroup
                      label={group.group}
                      key={group.group}
                    >
                      {group.items.map((food) => (
                        <option
                          value={food}
                          key={food}
                        >
                          {food}
                        </option>
                      ))}
                    </optgroup>
                  ))}

                </select>

              </div>

              <div className="form-field">
                <label>MQ135 Reading</label>

                <input
                  type="number"
                  min="0"
                  max="4095"
                  name="mq135"
                  value={form.mq135}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="form-field">
                <label>MQ3 Reading</label>

                <input
                  type="number"
                  min="0"
                  max="4095"
                  name="mq3"
                  value={form.mq3}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="form-field">
                <label>MQ4 Reading</label>

                <input
                  type="number"
                  min="0"
                  max="4095"
                  name="mq4"
                  value={form.mq4}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="form-field">
                <label>Temperature (°C)</label>

                <input
                  type="number"
                  step="any"
                  min="-20"
                  max="80"
                  name="temperature"
                  value={form.temperature}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="form-field">
                <label>Humidity (%)</label>

                <input
                  type="number"
                  step="any"
                  min="0"
                  max="100"
                  name="humidity"
                  value={form.humidity}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="form-field">
                <label>Days Stored</label>

                <input
                  type="number"
                  step="any"
                  min="0"
                  name="days_stored"
                  value={form.days_stored}
                  onChange={handleChange}
                  required
                />
              </div>

            </div>

            <button
              type="submit"
              className="predict-btn"
              disabled={predicting}
            >

              {predicting ? (
                <>
                  <Loader2 className="spin" size={18} />
                  Predicting...
                </>
              ) : (
                <>
                  <BrainCircuit size={18} />
                  Predict Freshness & Shelf Life
                </>
              )}

            </button>

          </form>

          <p className="data-note">
            Demo limitation: the current training targets are
            synthetic. Estimated days are for software demonstration
            only and must not be used to decide whether food is safe
            to eat.
          </p>

        </section>

        {/* Prediction History */}
        <section
          id="history"
          className="panel history-panel"
        >

          <div className="panel-heading">
            <div>
              <h3>Prediction History</h3>
              <p>Recent predictions retrieved from MongoDB</p>
            </div>

            <Database size={22} />
          </div>

          {loading ? (
            <p className="empty-state">
              Loading history...
            </p>
          ) : predictions.length === 0 ? (
            <p className="empty-state">
              No prediction records found.
            </p>
          ) : (

            <div className="table-wrapper">

              <table>

                <thead>
                  <tr>
                    <th>Food</th>
                    <th>Freshness</th>
                    <th>Remaining Shelf Life</th>
                    <th>Agreement</th>
                    <th>Date</th>
                  </tr>
                </thead>

                <tbody>

                  {predictions.map((item) => (

                    <tr key={item._id}>

                      <td>{item.fruit_type}</td>

                      <td>
                        <span
                          className={`status-badge ${freshnessClass(
                            item.predicted_freshness
                          )}`}
                        >
                          {item.predicted_freshness}
                        </span>
                      </td>

                      <td>
                        {displayDays(
                          item.remaining_shelf_life_days
                        )}
                      </td>

                      <td>
                        {item.voting_agreement_percentage == null
                          ? "—"
                          : `${item.voting_agreement_percentage}%`}
                      </td>

                      <td>
                        {item.createdAt
                          ? new Date(item.createdAt).toLocaleString()
                          : "—"}
                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

          )}

        </section>

        {/* Footer */}
        <footer className="footer">
          <Leaf size={16} />
          FoodGuard AI — Food Freshness and Shelf-Life Prediction
        </footer>

      </main>
    </div>
  );
}

export default App;
