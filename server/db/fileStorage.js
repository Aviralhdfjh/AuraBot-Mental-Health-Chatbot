const fs = require('fs').promises;
const path = require('path');

class FileStorage {
  constructor() {
    this.dataDir = path.join(__dirname, 'data');
    this.files = {
      users: path.join(this.dataDir, 'users.json'),
      messages: path.join(this.dataDir, 'messages.json'),
      feedback: path.join(this.dataDir, 'feedback.json')
    };
    this.init();
  }

  async init() {
    await fs.mkdir(this.dataDir, { recursive: true });
    for (const file of Object.values(this.files)) {
      try {
        await fs.access(file);
      } catch {
        await fs.writeFile(file, '[]');
      }
    }
  }

  async read(file) {
    try {
      const data = await fs.readFile(file, 'utf8');
      return JSON.parse(data);
    } catch {
      return [];
    }
  }

  async write(file, data) {
    await fs.writeFile(file, JSON.stringify(data, null, 2));
  }

  // Users
  async findUser(query) {
    const users = await this.read(this.files.users);
    return users.find(u => 
      (query.email && u.email === query.email) || 
      (query._id && u._id === query._id)
    );
  }

  async createUser(data) {
    const users = await this.read(this.files.users);
    const user = {
      _id: Date.now().toString(),
      ...data,
      mood_history: [],
      createdAt: new Date().toISOString()
    };
    users.push(user);
    await this.write(this.files.users, users);
    return user;
  }

  async updateUser(userId, updates) {
    const users = await this.read(this.files.users);
    const idx = users.findIndex(u => u._id === userId);
    if (idx === -1) return null;
    
    users[idx] = { ...users[idx], ...updates };
    await this.write(this.files.users, users);
    return users[idx];
  }

  // Messages
  async findMessages(query) {
    const messages = await this.read(this.files.messages);
    return messages
      .filter(m => !query.userId || m.userId === query.userId)
      .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));
  }

  async createMessage(data) {
    const messages = await this.read(this.files.messages);
    const msg = {
      _id: Date.now().toString() + Math.random().toString(36).slice(2, 9),
      ...data,
      timestamp: new Date().toISOString()
    };
    messages.push(msg);
    await this.write(this.files.messages, messages);
    return msg;
  }

  async deleteMessages(query) {
    const messages = await this.read(this.files.messages);
    const filtered = messages.filter(m => m.userId !== query.userId);
    await this.write(this.files.messages, filtered);
  }

  // Feedback
  async createFeedback(data) {
    const feedback = await this.read(this.files.feedback);
    const fb = {
      _id: Date.now().toString(),
      ...data,
      timestamp: new Date().toISOString()
    };
    feedback.push(fb);
    await this.write(this.files.feedback, feedback);
    return fb;
  }
}

module.exports = new FileStorage();