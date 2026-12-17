const { ApolloServer, gql } = require("apollo-server");
const typeDefs = gql`
  type User { id: ID!, name: String! }
  type Query { user(id: ID!): User }
`;
const users = { 1: { id: 1, name: "Alice" } };
const resolvers = { Query: { user: (_, { id }) => users[id] } };
new ApolloServer({ typeDefs, resolvers }).listen(4000).then(({ url }) => console.log("GraphQL on " + url));
