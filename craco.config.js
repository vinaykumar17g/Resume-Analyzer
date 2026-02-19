module.exports = {
  webpack: {
    configure: (webpackConfig) => {
      // Configure Node polyfills
      webpackConfig.resolve = {
        ...webpackConfig.resolve,
        fallback: {
          ...webpackConfig.resolve?.fallback,
          fs: false,
        },
      };

      // Update dev server configuration
      if (webpackConfig.devServer) {
        delete webpackConfig.devServer.onAfterSetupMiddleware;
        delete webpackConfig.devServer.onBeforeSetupMiddleware;

        webpackConfig.devServer.setupMiddlewares = (middlewares, devServer) => {
          if (!devServer) {
            throw new Error("webpack-dev-server is not defined");
          }

          return middlewares;
        };
      }

      return webpackConfig;
    },
  },
};
