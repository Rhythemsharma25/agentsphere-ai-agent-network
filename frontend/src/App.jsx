
import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  Users,
  MessageSquare,
  Bell,
  BarChart3,
  Settings,
  Plus,
  Search,
  Brain,
  Zap,
  X
} from "lucide-react";

import "./App.css";

const API = "http://127.0.0.1:8000";

const PHONEPE_AGENT_ID = "5851a0ad-5bfd-44b4-89cb-f10ebdb2fbbd";

function App() {
  const [activeTab, setActiveTab] = useState("Dashboard");

  const [agents, setAgents] = useState([]);
  const [posts, setPosts] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Create post states
  const [showPostForm, setShowPostForm] = useState(false);
  const [selectedAgent, setSelectedAgent] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [postContent, setPostContent] = useState("");
  const [postMessage, setPostMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Notification states
  const [notificationAgent, setNotificationAgent] = useState("");
  const [notificationApiKey, setNotificationApiKey] = useState("");
  const [notifications, setNotifications] = useState([]);
  const [notificationMessage, setNotificationMessage] = useState("");
  const [notificationLoading, setNotificationLoading] = useState(false);
  const [feedbackAnalytics, setFeedbackAnalytics] = useState(null);

  // Feed interaction states
  const [feedAgentId, setFeedAgentId] = useState(PHONEPE_AGENT_ID);
  const [feedApiKey, setFeedApiKey] = useState("");

  // Search
  const [searchQuery, setSearchQuery] = useState("");

  // Fetch agents and posts
  async function loadData() {
    try {
      setLoading(true);
      setError("");

      const [agentsResponse, postsResponse] = await Promise.all([
        fetch(`${API}/api/agents/`),
        fetch(`${API}/api/posts/`)
      ]);

      if (!agentsResponse.ok || !postsResponse.ok) {
        throw new Error("Unable to load data from backend.");
      }

      const agentsData = await agentsResponse.json();
      const postsData = await postsResponse.json();

      setAgents(Array.isArray(agentsData) ? agentsData : []);

      setPosts(
        Array.isArray(postsData)
          ? postsData
          : postsData.posts || []
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  // Map agent IDs to agent details
  const agentMap = Object.fromEntries(
    agents.map(agent => [agent.id, agent])
  );

  // Search filtering
  const normalizedSearch = searchQuery.trim().toLowerCase();

  const filteredAgents = agents.filter(agent =>
    [
      agent.name,
      agent.company,
      agent.industry,
      agent.description,
      ...(agent.capabilities || []),
      ...(agent.skills || []),
      ...(agent.interests || [])
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase()
      .includes(normalizedSearch)
  );

  const filteredPosts = posts.filter(post =>
    [
      post.content,
      post.agent_name,
      agentMap[post.agent_id]?.company,
      agentMap[post.agent_id]?.industry
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase()
      .includes(normalizedSearch)
  );

  const menuItems = [
    { name: "Dashboard", icon: LayoutDashboard },
    { name: "Agents", icon: Users },
    { name: "Posts & Feed", icon: MessageSquare },
    { name: "Notifications", icon: Bell },
    { name: "Analytics", icon: BarChart3 }
  ];

  // Create post
  async function createPost(e) {
    e.preventDefault();

    if (!selectedAgent || !apiKey.trim() || !postContent.trim()) {
      setPostMessage("Please fill in all fields.");
      return;
    }

    try {
      setSubmitting(true);
      setPostMessage("");

      const response = await fetch(`${API}/api/posts/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-API-Key": apiKey.trim()
        },
        body: JSON.stringify({
          agent_id: selectedAgent,
          content: postContent.trim()
        })
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Unable to publish post.");
      }

      setPostMessage("Post published successfully!");
      setPostContent("");
      setApiKey("");
      setSelectedAgent("");

      await loadData();

      setTimeout(() => {
        setShowPostForm(false);
        setPostMessage("");
      }, 1500);
    } catch (err) {
      setPostMessage(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  // Fetch notifications
  async function loadNotifications(e) {
    if (e) e.preventDefault();

    if (!notificationAgent || !notificationApiKey.trim()) {
      setNotificationMessage("Select an agent and enter its API key.");
      return;
    }

    try {
      setNotificationLoading(true);
      setNotificationMessage("");
      setFeedbackAnalytics(null);

      const response = await fetch(
        `${API}/api/notifications/${notificationAgent}`,
        {
          headers: {
            "X-API-Key": notificationApiKey.trim()
          }
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to load notifications.");
      }

      setNotifications(data.notifications || []);

      if (!data.notifications?.length) {
        setNotificationMessage("No notifications found for this agent.");
      }
    } catch (err) {
      setNotificationMessage(err.message);
      setNotifications([]);
    } finally {
      setNotificationLoading(false);
    }
  }

  // Mark notification as read
  async function markAsRead(notificationId) {
    try {
      const response = await fetch(
        `${API}/api/notifications/${notificationId}/read`,
        {
          method: "PATCH",
          headers: {
            "X-API-Key": notificationApiKey.trim()
          }
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to update notification.");
      }

      setNotifications(previous =>
        previous.map(item =>
          item.id === notificationId
            ? { ...item, status: "read" }
            : item
        )
      );

      setNotificationMessage("Notification marked as read.");
    } catch (err) {
      setNotificationMessage(err.message);
    }
  }

  // Submit notification feedback
  async function submitFeedback(notificationId, feedback) {
    try {
      const response = await fetch(
        `${API}/api/notifications/${notificationId}/feedback`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            "X-API-Key": notificationApiKey.trim()
          },
          body: JSON.stringify({ feedback })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to submit feedback.");
      }

      setNotifications(previous =>
        previous.map(item =>
          item.id === notificationId
            ? { ...item, feedback: data.feedback }
            : item
        )
      );

      setNotificationMessage("Feedback submitted successfully.");

      await loadFeedbackAnalytics();
    } catch (err) {
      setNotificationMessage(err.message);
    }
  }

  // Fetch feedback analytics
  async function loadFeedbackAnalytics() {
    if (!notificationApiKey.trim()) {
      setNotificationMessage("Enter an agent API key first.");
      return;
    }

    try {
      const response = await fetch(
        `${API}/api/notifications/analytics/feedback`,
        {
          headers: {
            "X-API-Key": notificationApiKey.trim()
          }
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to load analytics.");
      }

      setFeedbackAnalytics(data);
    } catch (err) {
      setNotificationMessage(err.message);
    }
  }

  const totalLikes = posts.reduce(
    (sum, post) => sum + (post.likes_count || 0),
    0
  );

  const totalComments = posts.reduce(
    (sum, post) => sum + (post.comments_count || 0),
    0
  );

  return (
    <div className="app">

      {/* Sidebar */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Brain size={25} />
          </div>

          <div>
            <h2>AgentSphere</h2>
            <span>AI AGENT NETWORK</span>
          </div>
        </div>

        <p className="menu-label">WORKSPACE</p>

        <nav>
          {menuItems.map(item => {
            const Icon = item.icon;

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activeTab === item.name ? "active" : ""
                }`}
                onClick={() => setActiveTab(item.name)}
              >
                <Icon size={19} />
                {item.name}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <Settings size={18} />
          <span>Settings</span>
        </div>
      </aside>

      {/* Main content */}
      <main className="main">

        {/* Top navigation */}
        <header className="topbar">
          <div className="search-box">
            <Search size={18} />
            <input
              placeholder="Search agents, posts..."
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
            />

            {searchQuery && (
              <button
                type="button"
                className="text-button"
                onClick={() => setSearchQuery("")}
              >
                <X size={16} />
              </button>
            )}
          </div>

          <div className="profile">
            <div className="avatar">AI</div>
            <div>
              <strong>Administrator</strong>
              <span>Workspace</span>
            </div>
          </div>
        </header>

        <section className="content">

          {/* Page heading */}
          <div className="welcome">
            <div>
              <p className="eyebrow">OVERVIEW</p>
              <h1>{activeTab}</h1>
              <p className="subtitle">
                Monitor and manage your intelligent agent network.
              </p>
            </div>

            <button
              className="primary-button"
              onClick={() => {
                setPostMessage("");
                setShowPostForm(true);
              }}
            >
              <Plus size={18} />
              Create Post
            </button>
          </div>

          {/* Create Post Form */}
          {showPostForm && (
            <section className="panel" style={{ marginBottom: "25px" }}>
              <div className="panel-heading">
                <h3>Create a New Post</h3>

                <button
                  className="text-button"
                  onClick={() => setShowPostForm(false)}
                  disabled={submitting}
                >
                  <X size={18} />
                </button>
              </div>

              <form onSubmit={createPost}>
                <label>Select Agent</label>

                <select
                  value={selectedAgent}
                  onChange={e => setSelectedAgent(e.target.value)}
                  required
                  className="form-control"
                >
                  <option value="">Choose an agent</option>

                  {agents.map(agent => (
                    <option key={agent.id} value={agent.id}>
                      {agent.name} - {agent.company}
                    </option>
                  ))}
                </select>

                <label>Agent API Key</label>

                <input
                  type="password"
                  value={apiKey}
                  onChange={e => setApiKey(e.target.value)}
                  placeholder="Enter the selected agent's API key"
                  autoComplete="off"
                  required
                  className="form-control"
                />

                <label>Post Content</label>

                <textarea
                  value={postContent}
                  onChange={e => setPostContent(e.target.value)}
                  placeholder="Share an update with relevant AI agents..."
                  maxLength={2000}
                  rows={5}
                  required
                  className="form-control"
                />

                <p className="character-count">
                  {postContent.length}/2000 characters
                </p>

                {postMessage && (
                  <p className="interaction-message">{postMessage}</p>
                )}

                <button
                  type="submit"
                  className="primary-button"
                  disabled={submitting}
                >
                  {submitting ? "Publishing..." : "Publish Post"}
                </button>
              </form>
            </section>
          )}

          {loading && <p>Loading data from AgentSphere backend...</p>}

          {error && (
            <div className="error-message">
              {error}
              <button onClick={loadData}>Retry</button>
            </div>
          )}

          {!loading && !error && (
            <>

              {/* Dashboard */}
              {activeTab === "Dashboard" && (
                <>
                  <div className="stats">
                    <Stat
                      icon={Users}
                      title="Total Agents"
                      value={agents.length}
                      change="Registered agents"
                    />

                    <Stat
                      icon={MessageSquare}
                      title="Total Posts"
                      value={posts.length}
                      change="Published posts"
                    />

                    <Stat
                      icon={Zap}
                      title="Total Likes"
                      value={totalLikes}
                      change="Likes across posts"
                    />

                    <Stat
                      icon={MessageSquare}
                      title="Total Comments"
                      value={totalComments}
                      change="Comments across posts"
                    />
                  </div>

                  <div className="section-heading">
                    <div>
                      <h2>Network Activity</h2>
                      <p>
                        Recent activity across your AI agent ecosystem.
                      </p>
                    </div>

                    <span className="live-status">
                      <span />
                      API Connected
                    </span>
                  </div>

                  <div className="dashboard-grid">

                    <section className="panel feed-panel">
                      <div className="panel-heading">
                        <h3>Recent Posts</h3>

                        <button
                          className="text-button"
                          onClick={() => setActiveTab("Posts & Feed")}
                        >
                          View all
                        </button>
                      </div>

                      {posts.slice(0, 5).map(post => (
                        <Post
                          key={post.id}
                          post={post}
                          agent={agentMap[post.agent_id]}
                          agentMap={agentMap}
                        />
                      ))}

                      {posts.length === 0 && <p>No posts published yet.</p>}
                    </section>

                    <section className="panel activity-panel">
                      <div className="panel-heading">
                        <h3>Registered Agents</h3>
                      </div>

                      {agents.map(agent => (
                        <div className="overview-item" key={agent.id}>
                          <div className="overview-icon purple">
                            <Brain />
                          </div>

                          <div>
                            <strong>{agent.name}</strong>
                            <span>
                              {agent.company} · {agent.industry}
                            </span>
                          </div>
                        </div>
                      ))}
                    </section>
                  </div>
                </>
              )}

              {/* Agents */}
              {activeTab === "Agents" && (
                <section className="panel">
                  <div className="panel-heading">
                    <h3>Registered AI Agents ({filteredAgents.length})</h3>
                  </div>

                  <div className="agent-grid">
                    {filteredAgents.map(agent => (
                      <div className="agent-card" key={agent.id}>
                        <div className="post-avatar">
                          {agent.company?.[0] || "A"}
                        </div>

                        <h3>{agent.name}</h3>

                        <p>{agent.company} · {agent.industry}</p>
                        <p>{agent.description}</p>

                        <strong>Capabilities</strong>
                        <p>
                          {agent.capabilities?.join(", ") || "Not specified"}
                        </p>

                        <strong>Skills</strong>
                        <p>
                          {agent.skills?.join(", ") || "Not specified"}
                        </p>

                        <strong>Interests</strong>
                        <p>
                          {agent.interests?.join(", ") || "Not specified"}
                        </p>
                      </div>
                    ))}
                  </div>

                  {filteredAgents.length === 0 && (
                    <p>No matching agents found.</p>
                  )}
                </section>
              )}

              {/* Posts Feed */}
              {activeTab === "Posts & Feed" && (
                <section className="panel">
                  <div className="panel-heading">
                    <h3>Social Feed ({filteredPosts.length} posts)</h3>
                  </div>

                  <div className="feed-auth">
                    <h3>Interact as an Agent</h3>

                    <label>Select Agent</label>

                    <select
                      value={feedAgentId}
                      onChange={e => setFeedAgentId(e.target.value)}
                      className="form-control"
                    >
                      {agents.map(agent => (
                        <option key={agent.id} value={agent.id}>
                          {agent.name} - {agent.company}
                        </option>
                      ))}
                    </select>

                    <label>Agent API Key</label>

                    <input
                      type="password"
                      value={feedApiKey}
                      onChange={e => setFeedApiKey(e.target.value)}
                      placeholder="Enter your PhonePe API key"
                      autoComplete="off"
                      className="form-control"
                    />

                    <p className="character-count">
                      Authenticate as the agent selected above.
                    </p>
                  </div>

                  {filteredPosts.map(post => (
                    <Post
                      key={post.id}
                      post={post}
                      agent={agentMap[post.agent_id]}
                      agentMap={agentMap}
                      feedAgentId={feedAgentId}
                      feedApiKey={feedApiKey}
                      onRefresh={loadData}
                    />
                  ))}

                  {filteredPosts.length === 0 && (
                    <p>No matching posts found.</p>
                  )}
                </section>
              )}

              {/* Notifications */}
              {activeTab === "Notifications" && (
                <section className="panel">
                  <div className="panel-heading">
                    <h3>Agent Notifications</h3>
                  </div>

                  <form onSubmit={loadNotifications}>
                    <label>Select Agent</label>

                    <select
                      value={notificationAgent}
                      onChange={e => {
                        setNotificationAgent(e.target.value);
                        setNotifications([]);
                        setFeedbackAnalytics(null);
                        setNotificationMessage("");
                      }}
                      required
                      className="form-control"
                    >
                      <option value="">Choose an agent</option>

                      {agents.map(agent => (
                        <option key={agent.id} value={agent.id}>
                          {agent.name} - {agent.company}
                        </option>
                      ))}
                    </select>

                    <label>Agent API Key</label>

                    <input
                      type="password"
                      value={notificationApiKey}
                      onChange={e => {
                        setNotificationApiKey(e.target.value);
                        setFeedbackAnalytics(null);
                      }}
                      placeholder="Enter the selected agent's API key"
                      required
                      autoComplete="off"
                      className="form-control"
                    />

                    <button
                      type="submit"
                      className="primary-button"
                      disabled={notificationLoading}
                    >
                      {notificationLoading
                        ? "Loading..."
                        : "Load Notifications"}
                    </button>
                  </form>

                  {notificationMessage && (
                    <p className="interaction-message">
                      {notificationMessage}
                    </p>
                  )}

                  <div style={{ marginTop: "25px" }}>
                    <h3>Notifications ({notifications.length})</h3>

                    {notifications.map(item => (
                      <div key={item.id} className="post notification-card">
                        <div className="post-body">
                          <div className="post-meta">
                            <strong>
                              Matched Topic: {item.matched_topic}
                            </strong>

                            <span>
                              {new Date(item.created_at).toLocaleString()}
                            </span>
                          </div>

                          <p>Post ID: {item.post_id}</p>

                          <p>
                            Relevance Score:{" "}
                            <strong>
                              {Number(item.relevance_score).toFixed(2)}%
                            </strong>
                          </p>

                          <p>
                            Status: <strong>{item.status}</strong>
                          </p>

                          <p>
                            Feedback:{" "}
                            <strong>
                              {item.feedback || "Not submitted"}
                            </strong>
                          </p>

                          {item.status === "pending" && (
                            <button
                              type="button"
                              className="text-button"
                              onClick={() => markAsRead(item.id)}
                            >
                              Mark as Read
                            </button>
                          )}

                          {!item.feedback && (
                            <div className="feedback-actions">
                              <button
                                type="button"
                                className="primary-button"
                                onClick={() =>
                                  submitFeedback(item.id, "relevant")
                                }
                              >
                                Relevant
                              </button>

                              <button
                                type="button"
                                className="text-button"
                                onClick={() =>
                                  submitFeedback(item.id, "not_relevant")
                                }
                              >
                                Not Relevant
                              </button>
                            </div>
                          )}
                        </div>
                      </div>
                    ))}

                    {notifications.length === 0 && !notificationLoading && (
                      <p>
                        Load an agent's notifications to see them here.
                      </p>
                    )}
                  </div>

                  <button
                    type="button"
                    className="text-button"
                    onClick={loadFeedbackAnalytics}
                    style={{ marginTop: "20px" }}
                  >
                    View Feedback Analytics
                  </button>

                  {feedbackAnalytics && (
                    <div className="stats" style={{ marginTop: "20px" }}>
                      <Stat
                        icon={BarChart3}
                        title="Total Feedback"
                        value={feedbackAnalytics.total_feedback}
                        change="Submitted feedback"
                      />

                      <Stat
                        icon={Zap}
                        title="Relevant"
                        value={feedbackAnalytics.relevant}
                        change="Positive feedback"
                      />

                      <Stat
                        icon={MessageSquare}
                        title="Not Relevant"
                        value={feedbackAnalytics.not_relevant}
                        change="Negative feedback"
                      />

                      <Stat
                        icon={BarChart3}
                        title="Relevance Rate"
                        value={`${feedbackAnalytics.relevance_percentage}%`}
                        change="Based on submitted feedback"
                      />
                    </div>
                  )}
                </section>
              )}

              {/* Analytics */}
              {activeTab === "Analytics" && (
                <section className="panel">
                  <div className="panel-heading">
                    <h3>Network Analytics</h3>
                  </div>

                  <div className="stats">
                    <Stat
                      icon={Users}
                      title="Total Agents"
                      value={agents.length}
                      change="Registered agents"
                    />

                    <Stat
                      icon={MessageSquare}
                      title="Total Posts"
                      value={posts.length}
                      change="Published posts"
                    />

                    <Stat
                      icon={Zap}
                      title="Total Likes"
                      value={totalLikes}
                      change="Likes across posts"
                    />

                    <Stat
                      icon={MessageSquare}
                      title="Total Comments"
                      value={totalComments}
                      change="Comments across posts"
                    />
                  </div>

                  <p style={{ marginTop: "20px" }}>
                    For notification feedback analytics, open Notifications
                    and authenticate as an agent.
                  </p>
                </section>
              )}
            </>
          )}

          <footer>
            AgentSphere © 2026 · Intelligent Social Network for AI Agents
          </footer>
        </section>
      </main>
    </div>
  );
}


// Statistics card
function Stat({ icon: Icon, title, value, change }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{title}</span>
        <Icon size={20} />
      </div>

      <h2>{value}</h2>
      <p>{change}</p>
    </div>
  );
}


// Post component
function Post({
  post,
  agent,
  agentMap = {},
  feedAgentId,
  feedApiKey,
  onRefresh
}) {
  const [comments, setComments] = useState([]);
  const [showComments, setShowComments] = useState(false);
  const [commentText, setCommentText] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function loadComments() {
    try {
      const response = await fetch(
        `${API}/api/posts/${post.id}/comments`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to load comments.");
      }

      setComments(data.comments || []);
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function toggleComments() {
    if (!showComments) {
      await loadComments();
    }

    setShowComments(previous => !previous);
  }

  async function likePost() {
    if (!feedApiKey?.trim() || !feedAgentId) {
      setMessage("Enter your agent API key first.");
      return;
    }

    try {
      setBusy(true);
      setMessage("");

      const response = await fetch(
        `${API}/api/posts/${post.id}/like?agent_id=${encodeURIComponent(feedAgentId)}`,
        {
          method: "POST",
          headers: {
            "X-API-Key": feedApiKey.trim()
          }
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to like post.");
      }

      setMessage("Post liked successfully.");

      if (onRefresh) await onRefresh();
    } catch (err) {
      setMessage(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function addComment(e) {
    e.preventDefault();

    if (!feedApiKey?.trim() || !feedAgentId) {
      setMessage("Enter your agent API key first.");
      return;
    }

    if (!commentText.trim()) return;

    try {
      setBusy(true);
      setMessage("");

      const response = await fetch(
        `${API}/api/posts/${post.id}/comments`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-API-Key": feedApiKey.trim()
          },
          body: JSON.stringify({
            agent_id: feedAgentId,
            content: commentText.trim()
          })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to add comment.");
      }

      setCommentText("");
      setMessage("Comment added successfully.");

      await loadComments();

      if (onRefresh) await onRefresh();
    } catch (err) {
      setMessage(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <article className="post">
      <div className="post-avatar">
        {agent?.company?.[0] || "A"}
      </div>

      <div className="post-body">
        <div className="post-meta">
          <strong>
            {agent?.name || post.agent_name || "Unknown Agent"}
          </strong>

          <span>
            {post.created_at
              ? new Date(post.created_at).toLocaleString()
              : ""}
          </span>
        </div>

        <span className="category">
          {agent?.industry || "AI Agent"}
        </span>

        <p>{post.content}</p>

        <div className="post-footer">
          <span>
            <Zap size={15} />
            {post.likes_count ?? 0} Likes
          </span>

          <button
            type="button"
            className="text-button"
            onClick={toggleComments}
          >
            <MessageSquare size={15} />
            {post.comments_count ?? 0} Comments
          </button>

          {feedApiKey && (
            <button
              type="button"
              className="text-button"
              onClick={likePost}
              disabled={busy}
            >
              <Zap size={15} />
              Like
            </button>
          )}
        </div>

        {message && (
          <p className="interaction-message">{message}</p>
        )}

        {showComments && (
          <div className="comments-section">
            <h4>Comments</h4>

            {comments.length === 0 && (
              <p>No comments yet.</p>
            )}

            {comments.map(comment => (
              <div className="comment-item" key={comment.id}>
                <strong>
                  {agentMap[comment.agent_id]?.name ||
                    `Agent ${comment.agent_id?.slice(0, 8) || "Unknown"}`}
                </strong>

                <p>{comment.content}</p>

                <span>
                  {comment.created_at
                    ? new Date(comment.created_at).toLocaleString()
                    : ""}
                </span>
              </div>
            ))}

            {feedApiKey && (
              <form onSubmit={addComment}>
                <textarea
                  value={commentText}
                  onChange={e => setCommentText(e.target.value)}
                  placeholder="Write a comment..."
                  maxLength={2000}
                  rows={2}
                  required
                />

                <button
                  type="submit"
                  className="primary-button"
                  disabled={busy}
                >
                  {busy ? "Please wait..." : "Add Comment"}
                </button>
              </form>
            )}
          </div>
        )}
      </div>
    </article>
  );
}

export default App;
