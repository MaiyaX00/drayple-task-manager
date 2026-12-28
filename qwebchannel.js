"use strict";

var QWebChannelMessageTypes = {
    Init: 0,
    Idle: 1,
    Debug: 2,
    Call: 3,
    Reply: 4,
    Signal: 5,
    PropertyUpdate: 6,
    RegisterObject: 7,
    RemoveObject: 8,
    DisconnectId: 9,
    ConnectId: 10
};

var QWebChannel = function(transport, initCallback)
{
    if (typeof transport !== "object" || typeof transport.send !== "function") {
        console.error("The QWebChannel transport object is invalid!");
        return;
    }

    var self = this;
    this.transport = transport;

    this.send = function(data)
    {
        if (typeof data !== "string") {
            data = JSON.stringify(data);
        }
        self.transport.send(data);
    }

    this.transport.onmessage = function(message)
    {
        var data = message.data;
        if (typeof data === "string") {
            data = JSON.parse(data);
        }
        switch (data.type) {
            case QWebChannelMessageTypes.Signal:
                self.handleSignal(data);
                break;
            case QWebChannelMessageTypes.PropertyUpdate:
                self.handlePropertyUpdate(data);
                break;
            case QWebChannelMessageTypes.Reply:
                self.handleReply(data);
                break;
        }
    };

    this.execCallbacks = {};
    this.execId = 0;
    this.exec = function(data, callback)
    {
        if (!callback) {
            self.send(data);
            return;
        }
        var id = self.execId++;
        self.execCallbacks[id] = callback;
        data.id = id;
        self.send(data);
    };

    this.handleSignal = function(message)
    {
        var object = self.objects[message.object];
        if (object) {
            object.signalEmitted(message.signal, message.args);
        } else {
            console.warn("Unhandled signal: " + message.object + "::" + message.signal);
        }
    }

    this.handlePropertyUpdate = function(message)
    {
        for (var i in message.signals) {
            var object = self.objects[i];
            if (object) {
                object.propertyUpdate(message.signals[i]);
            } else {
                console.warn("Unhandled property update: " + i);
            }
        }
    }

    this.handleReply = function(message)
    {
        if (message.id !== undefined) {
            var callback = self.execCallbacks[message.id];
            if (callback) {
                delete self.execCallbacks[message.id];
                callback(message.data);
            }
        }
    }

    this.debug = function(message)
    {
        self.send({type: QWebChannelMessageTypes.Debug, data: message});
    };

    this.objects = {};

    this.setupObject = function(data)
    {
        var object = new QObject(data.id, data, self);
        self.objects[data.id] = object;
    }

    this.exec({type: QWebChannelMessageTypes.Init}, function(data) {
        for (var i in data) {
            self.setupObject(data[i]);
        }
        for (var i in self.objects) {
            self.objects[i].setPreCreatedChildObjects();
        }
        if (initCallback) {
            initCallback(self);
        }
        self.exec({type: QWebChannelMessageTypes.Idle});
    });
};

function QObject(id, data, webChannel)
{
    var self = this;
    this.id = id;
    this.webChannel = webChannel;
    this.signals = {};
    this.properties = {};

    this.setPreCreatedChildObjects = function()
    {
        for (var i in data.children) {
            var child = self.webChannel.objects[data.children[i]];
            if (child) {
                self[child.id] = child;
            }
        }
    };

    this.propertyUpdate = function(signals)
    {
        for (var i in signals) {
            var signalName = signals[i][0];
            var value = signals[i][1];
            self.properties[signalName] = value;
            if (self[signalName + "Changed"]) {
                self[signalName + "Changed"](value);
            }
        }
    };

    this.signalEmitted = function(signalName, args)
    {
        var callback = self.signals[signalName];
        if (callback) {
            callback.apply(callback, args);
        }
    };

    function addMethod(name)
    {
        self[name] = function() {
            var args = [];
            var callback;
            for (var i = 0; i < arguments.length; ++i) {
                if (typeof arguments[i] === "function") {
                    callback = arguments[i];
                } else {
                    args.push(arguments[i]);
                }
            }

            self.webChannel.exec({
                type: QWebChannelMessageTypes.Call,
                object: self.id,
                method: name,
                args: args
            }, callback);
        };
    }

    function addSignal(name)
    {
        self[name] = {
            connect: function(callback) {
                self.signals[name] = callback;
                self.webChannel.exec({
                    type: QWebChannelMessageTypes.ConnectId,
                    object: self.id,
                    signal: name
                });
            },
            disconnect: function(callback) {
                delete self.signals[name];
                self.webChannel.exec({
                    type: QWebChannelMessageTypes.DisconnectId,
                    object: self.id,
                    signal: name
                });
            }
        };
    }

    function addProperty(name, value)
    {
        self.properties[name] = value;
    }

    for (var i in data.methods) {
        addMethod(data.methods[i][0]);
    }

    for (var i in data.signals) {
        addSignal(data.signals[i][0]);
    }

    for (var i in data.properties) {
        addProperty(data.properties[i][0], data.properties[i][1]);
    }
}
