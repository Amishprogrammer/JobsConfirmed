const PushSubscription = require("../models/PushSubscription");

exports.saveSubscription = async (req, res) => {
  try {
    const subscription = req.body;

    if (!subscription.endpoint) {
      return res.status(400).json({ error: "Invalid subscription" });
    }

    const existing = await PushSubscription.findOne({
      $or: [
        { endpoint: subscription.endpoint }, // match by endpoint
        { userId: req.user.id }, // match by user
      ],
    });

    if (existing && existing.endpoint === subscription.endpoint) {
      return res.status(200).json({ message: "Already subscribed" });
    }

    if (existing && existing.userId.toString() === req.user.id.toString()) {
      existing.endpoint = subscription.endpoint;
      existing.keys = subscription.keys;
      existing.expirationTime = subscription.expirationTime;
      await existing.save();
      return res.status(200).json({ message: "Subscription updated" });
    }

    subscription.userId = req.user.id;
    subscription.role = req.user.role;

    const newSub = new PushSubscription(subscription);
    await newSub.save();

    res.status(201).json({ message: "Subscription saved successfully" });
  } catch (err) {
    console.error("Error saving subscription:", err);
    res.status(500).json({ error: "Failed to save subscription" });
  }
};
