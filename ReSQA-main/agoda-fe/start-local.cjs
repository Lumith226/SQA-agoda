"use strict";

// CRA 5 can derive an empty allowed host for proxy mode on a loopback bind.
// Supply explicit loopback hosts while retaining the project's proxy configuration.
process.env.NODE_ENV = "development";
process.env.HOST = "127.0.0.1";
process.env.BROWSER = "none";

require("react-scripts/config/env");
const configPath = require.resolve("react-scripts/config/webpackDevServer.config");
const createConfig = require(configPath);
require.cache[configPath].exports = (proxy) => ({
    ...createConfig(proxy, "localhost"),
    allowedHosts: ["localhost", "127.0.0.1"],
});

require("react-scripts/scripts/start");
